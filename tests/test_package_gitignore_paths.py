# -*- coding: utf-8 -*-
"""Issue #133: el empaquetado debe ignorar sólo lo que dice el ``.gitignore``.

El motor comparaba los patrones con barra contra el primer o el último
componente del nombre, así que ``docs/_build/`` excluía la carpeta ``docs``
entera del paquete. El resultado se veía como «borra todas las carpetas y sólo
queda ``dist``». Además, las líneas ``!patrón`` se trataban como texto literal,
así que un archivo que el usuario pedía conservar se perdía del paquete.
"""
from pathlib import Path
import shutil
import subprocess

import pytest

from lib.blindcubeEngine.BuildThread import FlangCompiler


def _compiler(project: Path, output: Path) -> FlangCompiler:
    return FlangCompiler(project, output, sandbox=False, log_callback=lambda _m: None)


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    (project / "docs" / "_build").mkdir(parents=True)
    (project / "docs" / "guide.txt").write_text("guia", encoding="utf-8")
    (project / "docs" / "_build" / "out.txt").write_text("basura", encoding="utf-8")
    (project / "releases").mkdir()
    (project / "releases" / "old.zip").write_bytes(b"old")
    (project / "app").mkdir()
    (project / "app" / "data.txt").write_text("datos", encoding="utf-8")
    (project / "details.xml").write_text("<app />", encoding="utf-8")
    (project / ".gitignore").write_text(
        "docs/_build/\nreleases/\n", encoding="utf-8"
    )
    return project


def test_nested_gitignore_pattern_keeps_its_parent_directory(tmp_path):
    project = _project(tmp_path)
    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()

    compiler._copy_package_files(package, "Linux")

    assert (package / "docs" / "guide.txt").read_text(encoding="utf-8") == "guia"
    assert not (package / "docs" / "_build").exists()
    assert not (package / "releases").exists()
    assert (package / "app" / "data.txt").is_file()


def test_should_exclude_matches_nested_patterns_by_relative_path(tmp_path):
    compiler = _compiler(_project(tmp_path), tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert compiler._should_exclude("docs", patterns) is False
    assert compiler._should_exclude("_build", patterns, relative="docs/_build") is True
    assert (
        compiler._should_exclude(
            "out.txt", patterns, relative="docs/_build/out.txt"
        )
        is True
    )
    assert (
        compiler._should_exclude("guide.txt", patterns, relative="docs/guide.txt")
        is False
    )
    # Los artefactos del compilador siguen excluyéndose por nombre.
    assert compiler._should_exclude("build", patterns) is True
    assert compiler._should_exclude("main.py", patterns) is True


def test_gitignore_negation_keeps_the_file_the_user_wants(tmp_path):
    """``!importante.log`` después de ``*.log`` conserva ese archivo."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "debug.log").write_text("ruido", encoding="utf-8")
    (project / "importante.log").write_text("dato", encoding="utf-8")
    (project / "notes.txt").write_text("nota", encoding="utf-8")
    (project / ".gitignore").write_text(
        "*.log\n!importante.log\n", encoding="utf-8"
    )
    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()

    compiler._copy_package_files(package, "Linux")

    assert not (package / "debug.log").exists()
    assert (package / "importante.log").read_text(encoding="utf-8") == "dato"
    assert (package / "notes.txt").read_text(encoding="utf-8") == "nota"


def test_gitignore_negation_uses_the_last_matching_pattern(tmp_path):
    """Como en git, manda la última coincidencia y no la primera."""
    project = tmp_path / "project"
    project.mkdir()
    (project / ".gitignore").write_text(
        "*.tmp\n!keep.tmp\nkeep.tmp\n!main.py\n", encoding="utf-8"
    )
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    # La segunda aparición vuelve a excluirlo: la negación anterior no manda.
    assert compiler._should_exclude("keep.tmp", patterns) is True
    assert compiler._should_exclude("other.tmp", patterns) is True
    # Una negación puede rescatar un ``.py`` del patrón por defecto.
    assert compiler._should_exclude("main.py", patterns) is False
    assert compiler._should_exclude("otro.py", patterns) is True


def test_gitignore_leading_slash_anchors_the_pattern_to_the_root(tmp_path):
    """``/docs`` sólo excluye la carpeta de la raíz, no una homónima anidada."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "docs").mkdir()
    (project / "sub" / "docs").mkdir(parents=True)
    (project / "sub" / "docs" / "nota.txt").write_text("nota", encoding="utf-8")
    (project / ".gitignore").write_text("/docs\n", encoding="utf-8")
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert compiler._should_exclude("docs", patterns, relative="docs") is True
    assert (
        compiler._should_exclude("nota.txt", patterns, relative="docs/nota.txt")
        is True
    )
    assert (
        compiler._should_exclude("docs", patterns, relative="sub/docs") is False
    )
    assert (
        compiler._should_exclude(
            "nota.txt", patterns, relative="sub/docs/nota.txt"
        )
        is False
    )


def _package(project: Path, tmp_path: Path) -> Path:
    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()
    compiler._copy_package_files(package, "Linux")
    return package


def test_nested_gitignore_excludes_files_in_its_own_folder(tmp_path):
    """Un ``.gitignore`` anidado debe aplicarse dentro de su carpeta (issue #133)."""
    project = tmp_path / "project"
    (project / "sub").mkdir(parents=True)
    (project / "sub" / ".gitignore").write_text("secret.txt\n", encoding="utf-8")
    (project / "sub" / "secret.txt").write_text("clave", encoding="utf-8")
    (project / "sub" / "ok.txt").write_text("dato", encoding="utf-8")
    (project / "root.txt").write_text("raiz", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "sub" / "secret.txt").exists()
    assert (package / "sub" / "ok.txt").read_text(encoding="utf-8") == "dato"
    assert (package / "root.txt").read_text(encoding="utf-8") == "raiz"
    # El propio .gitignore no viaja en el paquete.
    assert not (package / "sub" / ".gitignore").exists()


def test_nested_gitignore_does_not_leak_into_sibling_folders(tmp_path):
    """El ámbito de un ``.gitignore`` anidado termina en su carpeta."""
    project = tmp_path / "project"
    for name in ("uno", "dos"):
        (project / name).mkdir(parents=True)
        (project / name / "nota.txt").write_text(name, encoding="utf-8")
    (project / "uno" / ".gitignore").write_text("nota.txt\n", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "uno" / "nota.txt").exists()
    assert (package / "dos" / "nota.txt").read_text(encoding="utf-8") == "dos"


def test_nested_gitignore_can_reinclude_a_root_ignored_file(tmp_path):
    """Como en git, el ``.gitignore`` más profundo tiene la última palabra."""
    project = tmp_path / "project"
    (project / "sub").mkdir(parents=True)
    (project / ".gitignore").write_text("*.log\n", encoding="utf-8")
    (project / "sub" / ".gitignore").write_text("!keep.log\n", encoding="utf-8")
    (project / "sub" / "keep.log").write_text("dato", encoding="utf-8")
    (project / "sub" / "ruido.log").write_text("ruido", encoding="utf-8")
    (project / "raiz.log").write_text("raiz", encoding="utf-8")

    package = _package(project, tmp_path)

    assert (package / "sub" / "keep.log").read_text(encoding="utf-8") == "dato"
    assert not (package / "sub" / "ruido.log").exists()
    assert not (package / "raiz.log").exists()


def test_nested_gitignore_anchored_pattern_stays_in_its_folder(tmp_path):
    """``/data`` dentro de ``sub/`` no excluye ``sub/deep/data``."""
    project = tmp_path / "project"
    (project / "sub" / "data").mkdir(parents=True)
    (project / "sub" / "deep" / "data").mkdir(parents=True)
    (project / "sub" / ".gitignore").write_text("/data\n", encoding="utf-8")
    (project / "sub" / "data" / "uno.txt").write_text("uno", encoding="utf-8")
    (project / "sub" / "deep" / "data" / "dos.txt").write_text("dos", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "sub" / "data").exists()
    assert (package / "sub" / "deep" / "data" / "dos.txt").is_file()


def test_gitignore_wildcard_does_not_cross_directories(tmp_path):
    """``assets/img/*.png`` no excluye ``assets/img/icons/b.png``, como git."""
    project = tmp_path / "project"
    (project / "assets" / "img" / "icons").mkdir(parents=True)
    (project / "assets" / "img" / "a.png").write_bytes(b"a")
    (project / "assets" / "img" / "icons" / "b.png").write_bytes(b"b")
    (project / ".gitignore").write_text("assets/img/*.png\n", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "assets" / "img" / "a.png").exists()
    assert (package / "assets" / "img" / "icons" / "b.png").read_bytes() == b"b"


def test_gitignore_double_star_matches_zero_or_more_folders(tmp_path):
    """``foo/**/b.txt`` excluye ``foo/b.txt`` y ``foo/deep/b.txt``."""
    project = tmp_path / "project"
    (project / "foo" / "deep").mkdir(parents=True)
    (project / "foo" / "b.txt").write_text("cero", encoding="utf-8")
    (project / "foo" / "deep" / "b.txt").write_text("uno", encoding="utf-8")
    (project / "foo" / "deep" / "keep.txt").write_text("keep", encoding="utf-8")
    (project / ".gitignore").write_text("foo/**/b.txt\n", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "foo" / "b.txt").exists()
    assert not (package / "foo" / "deep" / "b.txt").exists()
    assert (package / "foo" / "deep" / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_directory_only_pattern_keeps_a_file_with_that_name(tmp_path):
    """``logs/`` excluye la carpeta pero no un archivo llamado ``logs`` (issue #133)."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "logs").mkdir()
    (project / "logs" / "a.txt").write_text("traza", encoding="utf-8")
    (project / "sub").mkdir()
    (project / "sub" / "logs").write_text("archivo", encoding="utf-8")
    (project / ".gitignore").write_text("logs/\n", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "logs").exists()
    assert (package / "sub" / "logs").read_text(encoding="utf-8") == "archivo"


def test_should_exclude_respects_directory_only_patterns(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / ".gitignore").write_text("logs/\n", encoding="utf-8")
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert compiler._should_exclude("logs", patterns, relative="logs", is_dir=True) is True
    assert compiler._should_exclude("logs", patterns, relative="sub/logs", is_dir=False) is False


def test_should_exclude_covers_files_inside_a_directory_only_pattern(tmp_path):
    """``logs/`` excluye lo que vive dentro aunque se juzgue un archivo suelto."""
    project = tmp_path / "project"
    project.mkdir()
    (project / ".gitignore").write_text("logs/\ndocs/_build/\n", encoding="utf-8")
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert (
        compiler._should_exclude(
            "trace.txt", patterns, relative="logs/trace.txt", is_dir=False
        )
        is True
    )
    assert (
        compiler._should_exclude(
            "out.html", patterns, relative="docs/_build/out.html", is_dir=False
        )
        is True
    )
    # Un patrón sin barra alcanza la carpeta homónima a cualquier nivel.
    assert (
        compiler._should_exclude(
            "trace.txt", patterns, relative="sub/logs/trace.txt", is_dir=False
        )
        is True
    )
    # El archivo homónimo sigue conservándose.
    assert (
        compiler._should_exclude("logs", patterns, relative="sub/logs", is_dir=False)
        is False
    )


def test_should_exclude_covers_files_inside_a_slashless_ignored_folder(tmp_path):
    """Un patrón sin barra que casa con una carpeta excluye todo su contenido.

    En git ``build`` excluye la carpeta y lo que hay dentro. La consulta directa
    sólo miraba el nombre de la entrada, así que decía que ``build/out.txt`` no
    estaba excluido aunque el empaquetado nunca lo copia.
    """
    project = tmp_path / "project"
    project.mkdir()
    (project / ".gitignore").write_text("tmpcache*\n", encoding="utf-8")
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert (
        compiler._should_exclude(
            "out.txt", patterns, relative="tmpcache/out.txt", is_dir=False
        )
        is True
    )
    assert (
        compiler._should_exclude(
            "a.txt", patterns, relative="sub/tmpcache1/a.txt", is_dir=False
        )
        is True
    )
    # Un archivo fuera de la carpeta ignorada se conserva.
    assert (
        compiler._should_exclude(
            "notas.txt", patterns, relative="notas.txt", is_dir=False
        )
        is False
    )


def test_should_exclude_agrees_with_git_for_slashless_directory_patterns(tmp_path):
    """La consulta directa y ``git check-ignore`` coinciden también sin ``/``."""
    if shutil.which("git") is None:
        pytest.skip("git no disponible")

    project = tmp_path / "project"
    (project / "tmpcache").mkdir(parents=True)
    (project / "sub" / "tmpcache1").mkdir(parents=True)
    (project / "tmpcache" / "out.txt").write_text("salida", encoding="utf-8")
    (project / "sub" / "tmpcache1" / "a.txt").write_text("a", encoding="utf-8")
    (project / "keep.txt").write_text("keep", encoding="utf-8")
    (project / ".gitignore").write_text("tmpcache*\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)

    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()
    for rel in (
        "tmpcache",
        "tmpcache/out.txt",
        "sub/tmpcache1",
        "sub/tmpcache1/a.txt",
        "keep.txt",
    ):
        ignored = (
            subprocess.run(
                ["git", "check-ignore", "--no-index", "-q", rel],
                cwd=project,
                check=False,
            ).returncode
            == 0
        )
        assert (
            compiler._should_exclude(
                Path(rel).name,
                patterns,
                relative=rel,
                is_dir=(project / rel).is_dir(),
            )
            is ignored
        ), rel


def test_should_exclude_agrees_with_git_for_directory_only_patterns(tmp_path):
    """La consulta directa y ``git check-ignore`` dan la misma respuesta."""
    if shutil.which("git") is None:
        pytest.skip("git no disponible")

    project = tmp_path / "project"
    (project / "logs").mkdir(parents=True)
    (project / "docs" / "_build").mkdir(parents=True)
    (project / "sub").mkdir()
    (project / "logs" / "trace.txt").write_text("traza", encoding="utf-8")
    (project / "docs" / "_build" / "out.html").write_text("salida", encoding="utf-8")
    (project / "sub" / "logs").write_text("archivo", encoding="utf-8")
    (project / "keep.txt").write_text("keep", encoding="utf-8")
    (project / ".gitignore").write_text("logs/\ndocs/_build/\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)

    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()
    for rel in (
        "logs",
        "logs/trace.txt",
        "docs/_build",
        "docs/_build/out.html",
        "sub/logs",
        "keep.txt",
    ):
        ignored = (
            subprocess.run(
                ["git", "check-ignore", "--no-index", "-q", rel],
                cwd=project,
                check=False,
            ).returncode
            == 0
        )
        assert (
            compiler._should_exclude(
                Path(rel).name,
                patterns,
                relative=rel,
                is_dir=(project / rel).is_dir(),
            )
            is ignored
        ), rel


def test_gitignore_escaped_space_matches_the_literal_file(tmp_path):
    """``a\\ b.txt`` casa con el archivo que lleva un espacio, no con un comodín."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "a b.txt").write_text("espacio", encoding="utf-8")
    (project / "keep.txt").write_text("keep", encoding="utf-8")
    (project / ".gitignore").write_text("a\\ b.txt\n", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "a b.txt").exists()
    assert (package / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_gitignore_escaped_brackets_match_the_literal_file(tmp_path):
    """``foo\\[1\\].txt`` excluye ``foo[1].txt`` pero no ``foo1.txt``."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "foo[1].txt").write_text("literal", encoding="utf-8")
    (project / "foo1.txt").write_text("clase", encoding="utf-8")
    (project / ".gitignore").write_text("foo\\[1\\].txt\n", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "foo[1].txt").exists()
    assert (package / "foo1.txt").read_text(encoding="utf-8") == "clase"


def test_package_selection_matches_git_for_escaped_patterns(tmp_path):
    """El paquete conserva exactamente los archivos que ``git`` no ignora."""
    if shutil.which("git") is None:
        pytest.skip("git no disponible")

    project = tmp_path / "project"
    project.mkdir()
    for name in ("a b.txt", "foo[1].txt", "keep.txt", "other.log"):
        (project / name).write_text(name, encoding="utf-8")
    (project / ".gitignore").write_text(
        "a\\ b.txt\nfoo\\[1\\].txt\n*.log\n", encoding="utf-8"
    )
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)

    raw = subprocess.run(
        ["git", "ls-files", "-o", "--exclude-standard", "-z"],
        cwd=project,
        capture_output=True,
        check=True,
    ).stdout
    expected = {path for path in raw.decode().split("\0") if path}

    package = _package(project, tmp_path)
    copied = {
        path.relative_to(package).as_posix()
        for path in package.rglob("*")
        if path.is_file()
    }

    # ``.gitignore`` se excluye siempre por los patrones del empaquetador.
    expected.discard(".gitignore")
    assert copied == expected


def _git_ignores(project: Path, rel: str) -> bool:
    return (
        subprocess.run(
            ["git", "check-ignore", "--no-index", "-q", "--", rel],
            cwd=project,
            check=False,
        ).returncode
        == 0
    )


def test_gitignore_negation_cannot_reinclude_inside_an_ignored_folder(tmp_path):
    """``logs/`` + ``!logs/keep.txt``: git no desciende y el archivo sigue fuera."""
    project = tmp_path / "project"
    (project / "logs").mkdir(parents=True)
    (project / "logs" / "keep.txt").write_text("keep", encoding="utf-8")
    (project / "logs" / "trace.txt").write_text("traza", encoding="utf-8")
    (project / "root.txt").write_text("raiz", encoding="utf-8")
    (project / ".gitignore").write_text(
        "logs/\n!logs/keep.txt\n", encoding="utf-8"
    )
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert (
        compiler._should_exclude(
            "keep.txt", patterns, relative="logs/keep.txt", is_dir=False
        )
        is True
    )
    package = _package(project, tmp_path)
    assert not (package / "logs").exists()
    assert (package / "root.txt").is_file()


def test_gitignore_reincluded_folder_allows_reincluded_content(tmp_path):
    """``!logs/`` re-incluye la carpeta y con ella su contenido."""
    project = tmp_path / "project"
    (project / "logs").mkdir(parents=True)
    (project / "logs" / "keep.txt").write_text("keep", encoding="utf-8")
    (project / "logs" / "trace.txt").write_text("traza", encoding="utf-8")
    (project / ".gitignore").write_text(
        "logs/\n!logs/\n!logs/keep.txt\n", encoding="utf-8"
    )
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert (
        compiler._should_exclude(
            "trace.txt", patterns, relative="logs/trace.txt", is_dir=False
        )
        is False
    )
    package = _package(project, tmp_path)
    assert (package / "logs" / "keep.txt").read_text(encoding="utf-8") == "keep"
    assert (package / "logs" / "trace.txt").read_text(encoding="utf-8") == "traza"


def test_gitignore_directory_negation_does_not_rescue_files_inside(tmp_path):
    """``!deep/`` re-incluye la carpeta, no los archivos que otro patrón excluye.

    En git una negación con ``/`` final sólo casa con la carpeta: un archivo de
    dentro sigue sujeto a los demás patrones (``*.log``, ``*.tmp``). El
    empaquetador hacía casar la negación con las carpetas antecesoras, así que
    ``!deep/`` rescataba ``logs/sub/deep/keep.log`` y el paquete conservaba
    ruido que git ignora.
    """
    project = tmp_path / "project"
    (project / "logs" / "sub" / "deep").mkdir(parents=True)
    (project / "deep" / "cachekeep").mkdir(parents=True)
    (project / "logs" / "sub" / "deep" / "keep.log").write_text(
        "ruido", encoding="utf-8"
    )
    (project / "deep" / "cachekeep" / "important.tmp").write_text(
        "ruido", encoding="utf-8"
    )
    (project / "keep.txt").write_text("keep", encoding="utf-8")
    (project / ".gitignore").write_text(
        "*.log\n*.tmp\n!deep/\n", encoding="utf-8"
    )
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert (
        compiler._should_exclude(
            "keep.log", patterns, relative="logs/sub/deep/keep.log", is_dir=False
        )
        is True
    )
    assert (
        compiler._should_exclude(
            "important.tmp",
            patterns,
            relative="deep/cachekeep/important.tmp",
            is_dir=False,
        )
        is True
    )
    assert (
        compiler._should_exclude(
            "keep.txt", patterns, relative="keep.txt", is_dir=False
        )
        is False
    )

    package = _package(project, tmp_path)
    assert not (package / "logs" / "sub" / "deep" / "keep.log").exists()
    assert not (package / "deep" / "cachekeep" / "important.tmp").exists()
    assert (package / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_gitignore_negation_of_an_ancestor_keeps_its_files(tmp_path):
    """Una negación que re-incluye la carpeta sí conserva su contenido.

    ``deep/*`` excluye ``deep/cachekeep``; ``!deep/cachekeep`` la vuelve a
    incluir y, como el patrón positivo no casa con el archivo de dentro, éste
    se conserva. La corrección anterior no debe perder este caso.
    """
    project = tmp_path / "project"
    (project / "deep" / "cachekeep").mkdir(parents=True)
    (project / "deep" / "other").mkdir(parents=True)
    (project / "deep" / "cachekeep" / "important.tmp").write_text(
        "dato", encoding="utf-8"
    )
    (project / "deep" / "other" / "ruido.tmp").write_text(
        "ruido", encoding="utf-8"
    )
    (project / ".gitignore").write_text(
        "deep/*\n!deep/cachekeep\n", encoding="utf-8"
    )
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert (
        compiler._should_exclude(
            "important.tmp",
            patterns,
            relative="deep/cachekeep/important.tmp",
            is_dir=False,
        )
        is False
    )
    assert (
        compiler._should_exclude(
            "ruido.tmp", patterns, relative="deep/other/ruido.tmp", is_dir=False
        )
        is True
    )

    package = _package(project, tmp_path)
    assert (package / "deep" / "cachekeep" / "important.tmp").is_file()
    assert not (package / "deep" / "other" / "ruido.tmp").exists()


def test_should_exclude_agrees_with_git_for_negations(tmp_path):
    """Matriz diferencial de negaciones contra ``git check-ignore``."""
    if shutil.which("git") is None:
        pytest.skip("git no disponible")

    project = tmp_path / "project"
    (project / "deep" / "cachekeep").mkdir(parents=True)
    (project / "deep" / "other").mkdir(parents=True)
    (project / "logs" / "sub" / "deep").mkdir(parents=True)
    (project / "cachekeep" / "keep.log").mkdir(parents=True)
    for rel in (
        "deep/cachekeep/important.tmp",
        "deep/other/ruido.tmp",
        "logs/sub/deep/keep.log",
        "cachekeep/keep.log/b.txt",
        "keep.txt",
    ):
        (project / rel).write_text(rel, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)

    compiler = _compiler(project, tmp_path / "out")
    patterns_to_check = (
        "*.log\n!deep/\n",
        "*.tmp\n!deep/\n",
        "deep/*\n!deep/cachekeep\n",
        "deep/*\n!deep/\n",
        "*.log\n!**/keep*\n",
        "logs/\n!logs/\n",
    )
    rels = [rel for rel, _is_dir in _walk(project)]
    for text in patterns_to_check:
        (project / ".gitignore").write_text(text, encoding="utf-8")
        patterns = compiler._load_gitignore_patterns()
        for rel in rels:
            assert (
                compiler._should_exclude(
                    Path(rel).name,
                    patterns,
                    relative=rel,
                    is_dir=(project / rel).is_dir(),
                )
                is _git_ignores(project, rel)
            ), (text, rel)


def test_gitignore_leading_space_is_literal(tmp_path):
    """`` foo`` casa con un archivo llamado « foo», no con ``foo``."""
    project = tmp_path / "project"
    (project / "foo").mkdir(parents=True)
    (project / "foo" / "x.txt").write_text("dato", encoding="utf-8")
    (project / " foo").write_text("espacio", encoding="utf-8")
    (project / ".gitignore").write_text(" foo\n", encoding="utf-8")
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert (
        compiler._should_exclude("foo", patterns, relative="foo", is_dir=True)
        is False
    )
    assert (
        compiler._should_exclude(" foo", patterns, relative=" foo", is_dir=False)
        is True
    )
    package = _package(project, tmp_path)
    assert (package / "foo" / "x.txt").read_text(encoding="utf-8") == "dato"
    assert not (package / " foo").exists()


def test_gitignore_trailing_spaces_follow_git(tmp_path):
    """Los espacios finales se ignoran salvo escapados; los tabuladores cuentan."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "baz").write_text("baz", encoding="utf-8")
    (project / "foo ").write_text("espacio", encoding="utf-8")
    (project / "foo").write_text("sin espacio", encoding="utf-8")
    (project / "tab\t").write_text("tabulador", encoding="utf-8")
    (project / "tab").write_text("sin tabulador", encoding="utf-8")
    (project / ".gitignore").write_text(
        "baz  \nfoo\\ \ntab\t\n", encoding="utf-8"
    )
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert compiler._should_exclude("baz", patterns, relative="baz", is_dir=False)
    assert compiler._should_exclude("foo ", patterns, relative="foo ", is_dir=False)
    assert not compiler._should_exclude("foo", patterns, relative="foo", is_dir=False)
    assert compiler._should_exclude("tab\t", patterns, relative="tab\t", is_dir=False)
    assert not compiler._should_exclude("tab", patterns, relative="tab", is_dir=False)


def test_gitignore_triple_star_behaves_like_double_star(tmp_path):
    """``foo/***/bar.txt`` cruza carpetas como ``**``."""
    project = tmp_path / "project"
    (project / "foo" / "deep" / "sub").mkdir(parents=True)
    (project / "foo" / "bar.txt").write_text("cero", encoding="utf-8")
    (project / "foo" / "deep" / "sub" / "bar.txt").write_text("dos", encoding="utf-8")
    (project / "foo" / "deep" / "keep.txt").write_text("keep", encoding="utf-8")
    (project / ".gitignore").write_text("foo/***/bar.txt\n", encoding="utf-8")

    package = _package(project, tmp_path)

    assert not (package / "foo" / "bar.txt").exists()
    assert not (package / "foo" / "deep" / "sub" / "bar.txt").exists()
    assert (package / "foo" / "deep" / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_gitignore_caret_negated_class_matches_like_git(tmp_path):
    """``f[^x]o`` excluye ``foo`` pero no ``fxo``, como git."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "foo").write_text("foo", encoding="utf-8")
    (project / "fxo").write_text("fxo", encoding="utf-8")
    (project / ".gitignore").write_text("f[^x]o\n", encoding="utf-8")
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert compiler._should_exclude("foo", patterns, relative="foo", is_dir=False)
    assert not compiler._should_exclude("fxo", patterns, relative="fxo", is_dir=False)


def test_gitignore_dot_prefix_and_double_slash_match_nothing(tmp_path):
    """``./foo``, ``x//y`` y ``x/./y`` no casan con nada, como en git."""
    project = tmp_path / "project"
    (project / "foo").mkdir(parents=True)
    (project / "x" / "y").mkdir(parents=True)
    (project / "foo" / "a.txt").write_text("a", encoding="utf-8")
    (project / "x" / "y" / "b.txt").write_text("b", encoding="utf-8")
    compiler = _compiler(project, tmp_path / "out")

    for pattern, relative in (
        ("./foo", "foo"),
        ("x//y", "x/y"),
        ("x/./y", "x/y"),
    ):
        (project / ".gitignore").write_text(pattern + "\n", encoding="utf-8")
        patterns = compiler._load_gitignore_patterns()
        assert (
            compiler._should_exclude(
                Path(relative).name, patterns, relative=relative, is_dir=True
            )
            is False
        ), pattern


def test_should_exclude_agrees_with_git_for_edge_patterns(tmp_path):
    """Matriz diferencial: la consulta directa coincide con ``git check-ignore``."""
    if shutil.which("git") is None:
        pytest.skip("git no disponible")

    project = tmp_path / "project"
    (project / "foo" / "deep" / "sub").mkdir(parents=True)
    (project / "logs").mkdir()
    (project / "sub" / "logs").mkdir(parents=True)
    for rel in (
        "foo/bar.txt",
        "foo/deep/bar.txt",
        "foo/deep/sub/bar.txt",
        "foo/deep/keep.txt",
        "logs/keep.txt",
        "logs/trace.txt",
        "sub/logs/keep.txt",
        "root.txt",
        " foo",
        "baz",
        "foo ",
        "foo",
    ):
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text(rel, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)

    compiler = _compiler(project, tmp_path / "out")
    patterns_to_check = (
        "logs/\n!logs/keep.txt\n",
        "logs/\n!logs/\n!logs/keep.txt\n",
        "foo/***/bar.txt\n",
        " foo\n",
        "baz  \nfoo\\ \n",
        "f[^x]o\n",
        "./foo\n",
        "x//y\n",
    )
    rels = [rel for rel, _is_dir in _walk(project)]
    for text in patterns_to_check:
        (project / ".gitignore").write_text(text, encoding="utf-8")
        patterns = compiler._load_gitignore_patterns()
        for rel in rels:
            assert (
                compiler._should_exclude(
                    Path(rel).name,
                    patterns,
                    relative=rel,
                    is_dir=(project / rel).is_dir(),
                )
                is _git_ignores(project, rel)
            ), (text, rel)


def _walk(project: Path):
    for path in sorted(project.rglob("*")):
        rel = path.relative_to(project).as_posix()
        if rel == ".git" or rel.startswith(".git/") or rel == ".gitignore":
            continue
        yield rel, path.is_dir()


def test_posix_classes_expand_to_ranges_fnmatch_understands():
    """``fnmatch`` no entiende ``[[:alpha:]]``; se traduce a rangos equivalentes."""
    expand = FlangCompiler._expand_posix_classes

    assert expand("[[:digit:]]*.log") == "[0-9]*.log"
    assert expand("x[[:digit:]]y") == "x[0-9]y"
    assert expand("[![:alpha:]_]") == "[!A-Za-z_]"
    assert expand("[[:alpha:][:digit:]]") == "[A-Za-z0-9]"
    assert expand("[[:upper:]]*.CFG") == "[A-Z]*.CFG"
    assert expand("[[:punct:]]") == "[:-@[-\x60{-~!-/]"
    # Sin corchetes externos, ``[:alpha:]`` es una expresión de corchetes normal.
    assert expand("[:alpha:]") == "[:alpha:]"
    # Una clase desconocida se deja intacta, como hace git.
    assert expand("[[:foo:]]") == "[[:foo:]]"


def test_should_exclude_agrees_with_git_for_posix_classes(tmp_path):
    """Matriz diferencial: las clases POSIX excluyen lo mismo que ``git``."""
    if shutil.which("git") is None:
        pytest.skip("git no disponible")

    project = tmp_path / "project"
    (project / "sub" / "deep").mkdir(parents=True)
    for rel in (
        "1.log", "a.log", "1.txt", "a.txt", "x1y", "xay", "_note.txt",
        "sub/2.log", "sub/b.log", "sub/deep/3.log", "sub/deep/c.log",
    ):
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rel, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)

    compiler = _compiler(project, tmp_path / "out")
    patterns_to_check = (
        "[[:digit:]]*.log\n",
        "[![:digit:]]*.log\n",
        "[[:alpha:]]*.txt\n",
        "[![:alpha:]].txt\n",
        "x[[:digit:]]y\n",
        "[[:alpha:][:digit:]]*.log\n",
        "[^[:digit:]]*.txt\n",
        "sub/[[:digit:]]*.log\n",
    )
    rels = [rel for rel, _is_dir in _walk(project)]
    for text in patterns_to_check:
        (project / ".gitignore").write_text(text, encoding="utf-8")
        patterns = compiler._load_gitignore_patterns()
        for rel in rels:
            assert (
                compiler._should_exclude(
                    Path(rel).name,
                    patterns,
                    relative=rel,
                    is_dir=(project / rel).is_dir(),
                )
                is _git_ignores(project, rel)
            ), (text, rel)


def test_package_selection_honors_posix_classes(tmp_path):
    """Un ``.gitignore`` con ``[[:digit:]]`` ya no deja basura en el paquete."""
    project = tmp_path / "project"
    (project / "logs").mkdir(parents=True)
    for rel in ("1.log", "app.log", "keep.txt", "logs/2.log", "logs/run.log"):
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rel, encoding="utf-8")
    (project / ".gitignore").write_text("[[:digit:]]*.log\n", encoding="utf-8")

    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()
    compiler._copy_package_files(package, "Linux")

    assert not (package / "1.log").exists()
    assert not (package / "logs" / "2.log").exists()
    assert (package / "app.log").is_file()
    assert (package / "logs" / "run.log").is_file()
    assert (package / "keep.txt").is_file()


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-16"])
def test_gitignore_saved_with_bom_or_utf16_still_excludes(tmp_path, encoding):
    """Un ``.gitignore`` con BOM o en UTF-16 conserva sus patrones.

    Guardar el archivo con el Bloc de notas como «UTF-8 con BOM» dejaba el
    primer patrón con ``\\ufeff`` delante y en «Unicode» (UTF-16) el lector
    lanzaba ``UnicodeDecodeError`` y descartaba todos los patrones, así que el
    paquete se llevaba archivos que el usuario había excluido.
    """
    project = tmp_path / "project"
    (project / "secrets").mkdir(parents=True)
    (project / "secrets" / "token.txt").write_text("token", encoding="utf-8")
    (project / "sub" / "scratch").mkdir(parents=True)
    (project / "sub" / "scratch" / "tmp.txt").write_text("tmp", encoding="utf-8")
    (project / "sub" / "keep.txt").write_text("keep", encoding="utf-8")
    (project / ".gitignore").write_text("secrets/\n", encoding=encoding)
    (project / "sub" / ".gitignore").write_text("scratch/\n", encoding=encoding)

    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()
    compiler._copy_package_files(package, "Linux")

    assert not (package / "secrets").exists()
    assert not (package / "sub" / "scratch").exists()
    assert (package / "sub" / "keep.txt").is_file()


def _git_repository(project: Path) -> None:
    """Crea un ``.git`` mínimo con la forma de un repositorio real."""
    (project / ".git" / "objects" / "ab").mkdir(parents=True)
    (project / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (project / ".git" / "config").write_text(
        "[remote \"origin\"]\n\turl = https://token@github.com/u/repo.git\n",
        encoding="utf-8",
    )
    (project / ".git" / "objects" / "ab" / "cdef").write_bytes(b"\x00binario")


def test_git_directory_is_never_packaged_despite_a_broad_negation(tmp_path):
    """``!*`` en el ``.gitignore`` no puede re-incluir ``.git`` (R-5b8e3a72).

    git nunca permite re-incluir ``.git``: los patrones por defecto del
    empaquetador se evalúan como cualquier otro y manda la última coincidencia,
    así que una negación amplia metía el historial completo —y la URL remota con
    su token— dentro del ``.iflapp``.
    """
    project = tmp_path / "project"
    project.mkdir()
    _git_repository(project)
    (project / "app.txt").write_text("app", encoding="utf-8")
    (project / "debug.log").write_text("ruido", encoding="utf-8")
    (project / ".gitignore").write_text("*.log\n!*\n", encoding="utf-8")

    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()
    compiler._copy_package_files(package, "Linux")

    assert not (package / ".git").exists()
    # La negación sigue funcionando para lo que sí es contenido del proyecto.
    assert (package / "debug.log").is_file()
    assert (package / "app.txt").is_file()


def test_nested_git_metadata_is_never_packaged(tmp_path):
    """Un ``.git`` anidado o el archivo de submódulo tampoco viajan al paquete."""
    project = tmp_path / "project"
    (project / "sub").mkdir(parents=True)
    (project / "vendor").mkdir()
    _git_repository(project / "sub")
    (project / "vendor" / ".git").write_text("gitdir: ../.git/modules/vendor\n", encoding="utf-8")
    (project / "sub" / "code.txt").write_text("codigo", encoding="utf-8")
    (project / ".gitignore").write_text("!*\n", encoding="utf-8")

    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()
    compiler._copy_package_files(package, "Linux")

    assert not (package / "sub" / ".git").exists()
    assert not (package / "vendor" / ".git").exists()
    assert (package / "sub" / "code.txt").is_file()


def test_should_exclude_always_rejects_git_metadata(tmp_path):
    """La exclusión de ``.git`` no depende de los patrones del proyecto."""
    project = tmp_path / "project"
    project.mkdir()
    (project / ".gitignore").write_text("!*\n", encoding="utf-8")
    compiler = _compiler(project, tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert compiler._should_exclude(".git", patterns, relative=".git", is_dir=True) is True
    assert compiler._should_exclude(".git", patterns, relative="sub/.git", is_dir=False) is True
    assert compiler._should_exclude("app.txt", patterns, relative="app.txt") is False
