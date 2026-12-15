# -*- coding: utf-8 -*-
"""Pacing del splash y diagnóstico de tirones del arranque (Q-027).

El splash no se retira hasta que han pasado ``minimum_splash_seconds()``. El
mínimo parte de 5 s y crece con los puntos de rendimiento del equipo (RAM y
núcleos), de modo que una máquina lenta tenga tiempo de dibujar la interfaz
antes de que la cortina se abra. Si el arranque sufre tirones, el módulo arma la
entrada de reporte con qué se ejecutó, cuánto tardó y los errores que quedaron.

Sin Qt: toda la decisión se puede probar sin interfaz.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence

DEFAULT_MIN_SECONDS = 5.0
# Grano del redondeo: el mínimo siempre es múltiplo de 0,25 s.
QUANTUM_SECONDS = 0.25
# Puntos de rendimiento: uno por cada 4 GB de RAM y uno por cada 4 núcleos.
_MAX_POINTS = 8
_POINTS_STEP_SECONDS = 0.125
# Por encima de esto una fase del arranque se considera un tirón perceptible.
LAG_THRESHOLD_SECONDS = 0.5
# Margen para el temporizador del splash: un pequeño sobrepaso del mínimo no es
# perceptible y suele ser jitter normal del planificador del sistema.
OVERDUE_TOLERANCE_SECONDS = 0.5

#: Variable de entorno para acortar (o anular) la espera en desarrollo y CI.
ENV_OVERRIDE = "PM_SPLASH_MIN_SECONDS"
#: Variable de entorno para volcar el perfil del arranque (issues #131/#134).
ENV_PROFILE = "PM_STARTUP_PROFILE"


def _report_text(key: str, fallback: str) -> str:
    """Texto del reporte en el idioma activo; sin catálogo usa el español."""
    try:
        from lib.i18n import tr

        translated = tr(key)
    except Exception:
        return fallback
    return fallback if translated == key else translated


def _phase_label(name: str) -> str:
    """Nombre legible de una fase; una fase desconocida conserva su clave."""
    return _report_text(f"startup.phase.{name}", name)


def available_ram_mb() -> Optional[int]:
    """RAM física en MB, o ``None`` si el sistema no la expone."""
    try:
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        if pages > 0 and page_size > 0:
            return int(pages * page_size // (1024 * 1024))
    except (AttributeError, OSError, ValueError):
        pass
    if os.name == "nt":  # pragma: no cover - sólo Windows
        try:
            import ctypes

            class _MemoryStatus(ctypes.Structure):
                _fields_ = [
                    ("length", ctypes.c_ulong),
                    ("memory_load", ctypes.c_ulong),
                    ("total_physical", ctypes.c_ulonglong),
                    ("available_physical", ctypes.c_ulonglong),
                    ("total_page_file", ctypes.c_ulonglong),
                    ("available_page_file", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong),
                    ("available_virtual", ctypes.c_ulonglong),
                    ("available_extended_virtual", ctypes.c_ulonglong),
                ]

            status = _MemoryStatus()
            status.length = ctypes.sizeof(_MemoryStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.total_physical // (1024 * 1024))
        except Exception:
            return None
    return None


def cpu_cores() -> int:
    return int(os.cpu_count() or 0)


def performance_points(ram_mb: Optional[int] = None, cores: Optional[int] = None) -> int:
    """Puntos de rendimiento del equipo; más puntos, más espera de splash."""
    ram = available_ram_mb() if ram_mb is None else ram_mb
    count = cpu_cores() if cores is None else cores
    points = 0
    if ram:
        points += int(max(0, int(ram)) // (4 * 1024))
    if count:
        points += int(max(0, int(count)) // 4)
    return max(0, min(points, _MAX_POINTS))


def minimum_splash_seconds(
    ram_mb: Optional[int] = None,
    cores: Optional[int] = None,
    environ: Optional[Dict[str, str]] = None,
) -> float:
    """Segundos mínimos que el splash permanece visible.

    Parte de 5 s y suma hasta 1 s según los puntos de rendimiento, redondeado a
    múltiplos de 0,25 s. ``PM_SPLASH_MIN_SECONDS`` la sobrescribe (tests y
    desarrollo).
    """
    raw = (environ if environ is not None else os.environ).get(ENV_OVERRIDE)
    if raw not in (None, ""):
        try:
            return max(0.0, float(raw))
        except (TypeError, ValueError):
            pass
    extra = performance_points(ram_mb, cores) * _POINTS_STEP_SECONDS
    value = DEFAULT_MIN_SECONDS + extra
    return round(value / QUANTUM_SECONDS) * QUANTUM_SECONDS


@dataclass(frozen=True)
class Phase:
    """Un tramo del arranque ya medido."""

    name: str
    seconds: float

    def describe(self) -> str:
        return f"{_phase_label(self.name)}: {self.seconds:.2f} s"


class StartupTimeline:
    """Cronómetro por fases del arranque.

    ``mark(name)`` cierra el tramo abierto con ese nombre y devuelve su
    duración.
    """

    def __init__(self, clock=time.perf_counter):
        self._clock = clock
        self._origin = clock()
        self._last = self._origin
        self._discarded = 0.0
        self._phases: List[Phase] = []

    @classmethod
    def start(cls, clock=time.perf_counter) -> "StartupTimeline":
        return cls(clock=clock)

    def mark(self, name: str) -> float:
        """Cierra la fase abierta, la registra con ``name`` y devuelve su duración."""
        now = self._clock()
        phase = Phase(str(name), max(0.0, now - self._last))
        self._phases.append(phase)
        self._last = now
        return phase.seconds

    def add(self, name: str, seconds: float) -> Phase:
        """Registra una fase medida fuera del cronómetro.

        La ventana principal mide sus tramos internos con su propio reloj; así
        el total de «ventana» no se parte y el reporte gana el desglose.
        """
        phase = Phase(str(name), max(0.0, float(seconds)))
        self._phases.append(phase)
        return phase

    def reset(self) -> float:
        """Descarta el tramo abierto sin registrarlo y devuelve su duración.

        Se usa para la espera mínima del splash: es pacing deliberado, no un
        tirón del arranque. Sin esto el tramo se cobraba a la fase siguiente
        («notificaciones») y el reporte culpaba al servicio equivocado.
        """
        now = self._clock()
        skipped = max(0.0, now - self._last)
        self._last = now
        self._discarded += skipped
        return skipped

    @property
    def phases(self) -> Sequence[Phase]:
        return tuple(self._phases)

    def total(self) -> float:
        return max(0.0, self._last - self._origin - self._discarded)

    def lags(self, threshold: float = LAG_THRESHOLD_SECONDS) -> List[Phase]:
        return [phase for phase in self._phases if phase.seconds >= threshold]

    def report_lines(self, limit: int = 8) -> List[str]:
        """Las fases más lentas primero, para el cuerpo del reporte."""
        ordered = sorted(self._phases, key=lambda phase: phase.seconds, reverse=True)
        return [phase.describe() for phase in ordered[:limit]]


class SplashWaiter:
    """Retrasa el cierre del splash hasta cumplir la espera mínima.

    ``schedule(delay, callback)`` agenda la comprobación siguiente (en Qt,
    ``QTimer.singleShot``). Sin ``schedule`` el cierre es inmediato: la espera
    es cosmética y nunca debe bloquear el arranque. ``ready_seconds`` guarda el
    tiempo real de arranque en el primer aviso, antes de la espera añadida.
    """

    def __init__(self, minimum: float, *, clock=time.perf_counter, schedule=None):
        self.minimum = max(0.0, float(minimum))
        self._clock = clock
        self._schedule = schedule
        self._deadline: Optional[float] = None
        self.ready_seconds: Optional[float] = None

    def arm(self) -> None:
        """Fija el instante a partir del cual ya se puede cerrar."""
        self._deadline = self._clock() + self.minimum

    def remaining(self) -> float:
        if self._deadline is None:
            return 0.0
        return max(0.0, self._deadline - self._clock())

    def overshoot(self) -> float:
        """Retraso de la compuerta más allá del mínimo deliberado.

        El mínimo del splash es pacing: se descarta del cronómetro. Pero si el
        bucle de eventos está ocupado (el primer fotograma de una ventana
        pesada) el aviso de cierre llega tarde y la cortina se queda en
        pantalla; ese exceso sí es un tirón y hay que medirlo, no silenciarlo.
        """
        if self._deadline is None:
            return 0.0
        return max(0.0, self._clock() - self._deadline)

    def request(self, close, *, timeline: Optional[StartupTimeline] = None) -> bool:
        """Cierra si ya toca; si no, agenda otro aviso. ``True`` si cerró."""
        if self.ready_seconds is None and timeline is not None:
            self.ready_seconds = timeline.total()
        remaining = self.remaining()
        if remaining > 0 and self._schedule is not None:
            self._schedule(remaining, lambda: self.request(close, timeline=timeline))
            return False
        close()
        return True


def profile_requested(environ: Optional[Dict[str, str]] = None) -> bool:
    """True si ``PM_STARTUP_PROFILE`` pide el volcado del arranque.

    Los issues #131/#134 están bloqueados esperando el perfil de la máquina del
    reporte; sin esta variable no había forma de obtenerlo, porque la
    aplicación sólo reportaba cuando ya había decidido que había tirones.
    """
    raw = (environ if environ is not None else os.environ).get(ENV_PROFILE, "")
    return str(raw).strip().lower() not in ("", "0", "false", "no", "off")


def format_startup_profile(
    timeline: StartupTimeline,
    *,
    minimum: Optional[float] = None,
    ready: Optional[float] = None,
) -> str:
    """Texto del perfil del arranque, con el mismo orden que el reporte.

    Las fases salen de la más lenta a la más rápida para que se pueda comparar
    con el cuerpo del issue sin reordenar nada a mano.
    """
    lines = ["=== Perfil de arranque (PM_STARTUP_PROFILE) ==="]
    if minimum is not None:
        lines.append(f"Espera mínima del splash: {float(minimum):.2f} s")
    if ready is not None:
        lines.append(f"Interfaz lista en: {float(ready):.2f} s")
    lines.append("Fases más lentas:")
    for phase in sorted(timeline.phases, key=lambda item: item.seconds, reverse=True):
        lines.append(f"- {phase.describe()}")
    lines.append(f"Total medido: {timeline.total():.2f} s")
    return "\n".join(lines)


def _signature(lags: Iterable[Phase], overdue: bool) -> str:
    """Huella estable: qué fases se pasaron de tiempo, no cuánto exactamente."""
    names = ",".join(sorted(phase.name for phase in lags))
    return f"{names}|overdue={int(overdue)}"


def startup_lag_report(
    timeline: StartupTimeline,
    *,
    errors: Sequence[str] = (),
    minimum: Optional[float] = None,
    ready: Optional[float] = None,
    threshold: float = LAG_THRESHOLD_SECONDS,
) -> Optional[dict]:
    """Entrada de reporte si el arranque sufrió tirones; ``None`` si fue fino.

    Un tirón es una fase que supera ``threshold`` o una interfaz que no estuvo
    lista más allá de la tolerancia de jitter después de la espera mínima del
    splash. ``ready`` es el tiempo real de arranque medido cuando la compuerta
    decidió: sin él se usa el total del cronómetro, que incluiría la espera
    deliberada del splash.
    """
    from lib import report_telemetry

    expected = minimum_splash_seconds() if minimum is None else float(minimum)
    measured = timeline.total() if ready is None else max(0.0, float(ready))
    measured_lags = timeline.lags(threshold)
    # El trabajo anterior a ``compuerta`` queda completamente cubierto por el
    # splash si la interfaz estuvo lista antes de su espera mínima. Reportarlo
    # como «tirón» genera falsos positivos (issues #72, #74 y #75): el usuario
    # no vio esa fase. Se conservan la compuerta, el desvanecido y la espera
    # extra, que sí pueden retrasar u ocultar la interfaz.
    #
    # El margen es la tolerancia de jitter, no cero: con 5,02 s sobre un mínimo
    # de 5,00 s la cortina siguió cubriendo el arranque y el usuario no vio
    # nada, pero ``measured < expected`` era falso y el reporte culpaba a fases
    # que nadie llegó a ver (issue #130).
    if measured - expected < OVERDUE_TOLERANCE_SECONDS:
        phase_names = [phase.name for phase in timeline.phases]
        try:
            visible_from = phase_names.index("compuerta") + 1
        except ValueError:
            visible_from = 0
        lags = [
            phase
            for index, phase in enumerate(timeline.phases)
            if phase in measured_lags
            and (index >= visible_from or phase.name == "espera_extra")
        ]
    else:
        lags = measured_lags
    overdue = measured - expected >= OVERDUE_TOLERANCE_SECONDS
    if not lags and not overdue:
        return None

    lines = [
        _report_text(
            "startup.lag_intro", "El arranque de Package Maker sufrió tirones."
        ),
        "",
    ]
    lines.append(
        _report_text(
            "startup.lag_minimum", "Espera mínima del splash: {seconds} s"
        ).format(seconds=f"{expected:.2f}")
    )
    lines.append(
        _report_text(
            "startup.lag_ready", "Interfaz lista en: {seconds} s"
        ).format(seconds=f"{measured:.2f}")
    )
    lines.append("")
    lines.append(_report_text("startup.lag_phases", "Fases más lentas:"))
    lines.extend(f"- {line}" for line in timeline.report_lines())
    pending = [str(error) for error in errors if str(error).strip()]
    if pending:
        errors_heading = _report_text(
            "startup.lag_errors", "Errores restantes del arranque:"
        )
        lines.extend(["", errors_heading])
        lines.extend(f"- {error}" for error in pending)

    if lags:
        slowest = max(lags, key=lambda phase: phase.seconds)
        title = _report_text(
            "startup.lag_title_slow",
            "[auto] Arranque con tirones ({seconds} s en {phase})",
        ).format(seconds=f"{slowest.seconds:.1f}", phase=_phase_label(slowest.name))
    else:
        title = _report_text(
            "startup.lag_title_ready",
            "[auto] Arranque lento: interfaz lista en {seconds} s",
        ).format(seconds=f"{measured:.1f}")
    return {
        "title": title[:240],
        "description": report_telemetry.sanitize("\n".join(lines)),
        "kind": "StartupLag",
        "fingerprint": report_telemetry.fingerprint(
            "StartupLag", _signature(lags, overdue)
        ),
        "environment": report_telemetry.collect_environment(),
        "auto": True,
    }
