# -*- coding: utf-8 -*-
"""Iconos SVG a medida para PackageMaker."""

import weakref
from typing import Optional

try:
    from PyQt6.QtCore import Qt, QByteArray, QSize
    from PyQt6.QtWidgets import QPushButton
    from PyQt6.QtGui import QGuiApplication, QIcon, QPixmap, QPixmapCache, QPainter
    from PyQt6.QtSvg import QSvgRenderer
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False
    class QIcon:
        def __init__(self, *args, **kwargs): pass
    class QPixmap:
        def __init__(self, *args, **kwargs): pass
    class QPushButton:
        def __init__(self, *args, **kwargs): pass

from lib.design_tokens import SIDEBAR_ICON_DARK, SIDEBAR_ICON_LIGHT, theme_is_dark

ACCENT = "#ffffff"
ACCENT_LIGHT = "#ff8a65"
MUTED = "#9aa4b2"

ICONS_SVG = {
    "crear": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M6 12H12M18 12H12M12 12V6M12 12V18" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "construir": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M20 5.99999L20 18C20 19.1046 19.1046 20 18 20H6C4.89543 20 4 19.1046 4 18V6C4 4.89543 4.89543 4 6 4H18C19.1045 4 19.9999 4.89543 20 5.99999Z" stroke="{ACCENT}"   stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 9V4" stroke="{ACCENT}"   stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "gestor": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M2 11V4.6C2 4.26863 2.26863 4 2.6 4H8.77805C8.92127 4 9.05977 4.05124 9.16852 4.14445L12.3315 6.85555C12.4402 6.94876 12.5787 7 12.722 7H21.4C21.7314 7 22 7.26863 22 7.6V11M2 11V19.4C2 19.7314 2.26863 20 2.6 20H21.4C21.7314 20 22 19.7314 22 19.4V11M2 11H22" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "config": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M12 15C13.6569 15 15 13.6569 15 12C15 10.3431 13.6569 9 12 9C10.3431 9 9 10.3431 9 12C9 13.6569 10.3431 15 12 15Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M19.6224 10.3954L18.5247 7.7448L20 6L18 4L16.2647 5.48295L13.5578 4.36974L12.9353 2H10.981L10.3491 4.40113L7.70441 5.51596L6 4L4 6L5.45337 7.78885L4.3725 10.4463L2 11V13L4.40111 13.6555L5.51575 16.2997L4 18L6 20L7.79116 18.5403L10.397 19.6123L11 22H13L13.6045 19.6132L16.2551 18.5155C16.6969 18.8313 18 20 18 20L20 18L18.5159 16.2494L19.6139 13.598L21.9999 12.9772L22 11L19.6224 10.3954Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "moonfix": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<circle cx="12" cy="12" r="10" stroke="{ACCENT}" stroke-width="1.5"/>
<path d="M7.63262 3.06689C8.98567 3.35733 9.99999 4.56025 9.99999 6.00007C9.99999 7.65693 8.65685 9.00007 6.99999 9.00007C5.4512 9.00007 4.17653 7.82641 4.01685 6.31997" stroke="{ACCENT}" stroke-width="1.5"/>
<path d="M22 13.0505C21.3647 12.4022 20.4793 12 19.5 12C17.567 12 16 13.567 16 15.5C16 17.2632 17.3039 18.7219 19 18.9646" stroke="{ACCENT}" stroke-width="1.5"/>
<path d="M14.5 8.51L14.51 8.49889" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M10 17C11.1046 17 12 16.1046 12 15C12 13.8954 11.1046 13 10 13C8.89543 13 8 13.8954 8 15C8 16.1046 8.89543 17 10 17Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "about": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M12 11.5V16.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 7.51L12.01 7.49889" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "instalar": f"""<svg width="100" height="100" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M11 16L11 11L3 11" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M21 8H15V10" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M15 18L15 21" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M11 19V21" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M11 3V6" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M21 15H15L15 13" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M11 9V11" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M21 3.6V20.4C21 20.7314 20.7314 21 20.4 21H3.6C3.26863 21 3 20.7314 3 20.4V3.6C3 3.26863 3.26863 3 3.6 3H20.4C20.7314 3 21 3.26863 21 3.6Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "desinstalar": f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M20 9L18.005 20.3463C17.8369 21.3026 17.0062 22 16.0353 22H7.96474C6.99379 22 6.1631 21.3026 5.99496 20.3463L4 9" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M21 6L15.375 6M3 6L8.625 6M8.625 6V4C8.625 2.89543 9.52043 2 10.625 2H13.375C14.4796 2 15.375 2.89543 15.375 4V6M8.625 6L15.375 6" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "download": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M12 3V15" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M7 10L12 15L17 10" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M4 17V19C4 20.1046 4.89543 21 6 21H18C19.1046 21 20 20.1046 20 19V17" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "refresh": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M21.8883 13.5C21.1645 18.3113 17.013 22 12 22C6.47715 22 2 17.5228 2 12C2 6.47715 6.47715 2 12 2C16.1006 2 19.6248 4.46819 21.1679 8" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M17 8H21.4C21.7314 8 22 7.73137 22 7.4V3" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "open_with": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M8 21H20.4C20.7314 21 21 20.7314 21 20.4V3.6C21 3.26863 20.7314 3 20.4 3H3.6C3.26863 3 3 3.26863 3 3.6V16" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3.5 20.5L12 12M12 12V16M12 12H8" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "pmcodeeditor": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M3 21L12 21H21" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12.2218 5.82839L15.0503 2.99996L20 7.94971L17.1716 10.7781M12.2218 5.82839L6.61522 11.435C6.42769 11.6225 6.32233 11.8769 6.32233 12.1421L6.32233 16.6776L10.8579 16.6776C11.1231 16.6776 11.3774 16.5723 11.565 16.3847L17.1716 10.7781M12.2218 5.82839L17.1716 10.7781" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "folder": f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M2.6 4H8.77805C8.92127 4 9.05977 4.05124 9.16852 4.14445L12.3315 6.85555C12.4402 6.94876 12.5787 7 12.722 7H21.4C21.7314 7 22 7.26863 22 7.6V10.4C22 10.7314 21.7314 11 21.4 11H2.6C2.26863 11 2 10.7314 2 10.4V4.6C2 4.26863 2.26863 4 2.6 4Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M22 10L22 14" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2 10V19.4C2 19.7314 2.26863 20 2.6 20H13" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M19 21C20.1046 21 21 20.1046 21 19C21 17.8954 20.1046 17 19 17C18.6357 17 18.2942 17.0974 18 17.2676C17.4022 17.6134 17 18.2597 17 19C17 19.7403 17.4022 20.3866 18 20.7324C18.2942 20.9026 18.6357 21 19 21Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M19 22C20.6569 22 22 20.6569 22 19C22 17.3431 20.6569 16 19 16C17.3431 16 16 17.3431 16 19C16 20.6569 17.3431 22 19 22Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="0.3 2"/>
</svg>""",
    "save": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M6 20L18 20" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 4V16M12 16L15.5 12.5M12 16L8.5 12.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "language": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M2 12C2 17.5228 6.47715 22 12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M13 2.04932C13 2.04932 16 5.99994 16 11.9999C16 17.9999 13 21.9506 13 21.9506" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M11 21.9506C11 21.9506 8 17.9999 8 11.9999C8 5.99994 11 2.04932 11 2.04932" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2.62964 15.5H21.3704" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2.62964 8.5H21.3704" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "font": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M4.5 7V5.4C4.5 5.17909 4.67909 5 4.9 5H19.1C19.3209 5 19.5 5.17909 19.5 5.4V7" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 5V19" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M8.5 19H15.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M7 9.5H9" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M15 9.5H17" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "restart": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M6.67742 20.5673C2.53141 18.0212 0.758026 12.7584 2.71678 8.1439C4.87472 3.0601 10.7453 0.68822 15.8291 2.84617C20.9129 5.00412 23.2848 10.8747 21.1269 15.9585C20.2837 17.945 18.8736 19.5174 17.1651 20.5673" stroke="{ACCENT}"   stroke-linecap="round" stroke-linejoin="round"/>
<path d="M17 16V20.4C17 20.7314 17.2686 21 17.6 21H22" stroke="{ACCENT}"   stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 22.01L12.01 21.9989" stroke="{ACCENT}"   stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "dpi": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M11 13.6V21H3.6C3.26863 21 3 20.7314 3 20.4V13H10.4C10.7314 13 11 13.2686 11 13.6Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M11 21H14" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3 13V10" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M6 3H3.6C3.26863 3 3 3.26863 3 3.6V6" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M14 3H10" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M21 10V14" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M18 3H20.4C20.7314 3 21 3.26863 21 3.6V6" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M18 21H20.4C20.7314 21 21 20.7314 21 20.4V18" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M11 10H14V13" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "palette": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M20.5096 9.54C20.4243 9.77932 20.2918 9.99909 20.12 10.1863C19.9483 10.3735 19.7407 10.5244 19.5096 10.63C18.2796 11.1806 17.2346 12.0745 16.5002 13.2045C15.7659 14.3345 15.3733 15.6524 15.3696 17C15.3711 17.4701 15.418 17.9389 15.5096 18.4C15.5707 18.6818 15.5747 18.973 15.5215 19.2564C15.4682 19.5397 15.3588 19.8096 15.1996 20.05C15.0649 20.2604 14.8877 20.4403 14.6793 20.5781C14.4709 20.7158 14.2359 20.8085 13.9896 20.85C13.4554 20.9504 12.9131 21.0006 12.3696 21C11.1638 21.0006 9.97011 20.7588 8.85952 20.2891C7.74893 19.8194 6.74405 19.1314 5.90455 18.2657C5.06506 17.4001 4.40807 16.3747 3.97261 15.2502C3.53714 14.1257 3.33208 12.9252 3.36959 11.72C3.4472 9.47279 4.3586 7.33495 5.92622 5.72296C7.49385 4.11097 9.60542 3.14028 11.8496 3H12.3596C14.0353 3.00042 15.6777 3.46869 17.1017 4.35207C18.5257 5.23544 19.6748 6.49885 20.4196 8C20.6488 8.47498 20.6812 9.02129 20.5096 9.52V9.54Z" stroke="{ACCENT}" stroke-width="1.5"/>
<path d="M8 16.01L8.01 15.9989" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M6 12.01L6.01 11.9989" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M8 8.01L8.01 7.99889" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 6.01L12.01 5.99889" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M16 8.01L16.01 7.99889" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "display": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M3.2 14.2222V4C3.2 2.89543 4.09543 2 5.2 2H18.8C19.9046 2 20.8 2.89543 20.8 4V14.2222M3.2 14.2222H20.8M3.2 14.2222L1.71969 19.4556C1.35863 20.7321 2.31762 22 3.64418 22H20.3558C21.6824 22 22.6414 20.7321 22.2803 19.4556L20.8 14.2222" stroke="{ACCENT}" stroke-width="1.5"/>
<path d="M11 19L13 19" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "touch": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M7 3.51555C8.4301 2.55827 10.1499 2 12 2C16.1031 2 19.5649 4.74572 20.6482 8.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M21 22V14" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3 22V11C3 9.94809 3.18046 8.93834 3.51212 8" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M18 22V11.3C18 7.82061 15.3137 5 12 5C8.68629 5 6 7.82061 6 11.3V14" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M6 22V18" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M9 22V11.15C9 9.4103 10.3431 8 12 8C12.8653 8 13.645 8.38466 14.1926 9" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M15 22V14" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 22V18.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 11V14" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "blur": f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M11.7 1.1732C11.8856 1.06603 12.1144 1.06603 12.3 1.17321L21.2263 6.3268C21.4119 6.43397 21.5263 6.63205 21.5263 6.84641V17.1536C21.5263 17.3679 21.4119 17.566 21.2263 17.6732L12.3 22.8268C12.1144 22.934 11.8856 22.934 11.7 22.8268L2.77372 17.6732C2.58808 17.566 2.47372 17.3679 2.47372 17.1536V6.84641C2.47372 6.63205 2.58808 6.43397 2.77372 6.32679L11.7 1.1732Z" stroke="{ACCENT}"  stroke-linecap="round" stroke-linejoin="round"/>
<path d="M17 15L7 15L12 7L17 15Z" stroke="{ACCENT}"  stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2.5 6.5L12 7" stroke="{ACCENT}"  stroke-linejoin="round"/>
<path d="M2.5 6.5L7 15" stroke="{ACCENT}"  stroke-linejoin="round"/>
<path d="M21.5 6.5L17 15" stroke="{ACCENT}"  stroke-linejoin="round"/>
<path d="M21.5 6.5L12 6.99995L12 1" stroke="{ACCENT}"  stroke-linejoin="round"/>
<path d="M21.5 17.5L17 15" stroke="{ACCENT}"  stroke-linejoin="round"/>
<path d="M2.5 17.5L7 15" stroke="{ACCENT}"  stroke-linejoin="round"/>
<path d="M7 15L12 23L17 15" stroke="{ACCENT}"  stroke-linejoin="round"/>
</svg>""",
    "collapse": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M20 20L15 15M15 15V19M15 15H19" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M4 20L9 15M9 15V19M9 15H5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M20 4L15 9M15 9V5M15 9H19" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M4 4L9 9M9 9V5M9 9H5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "expand": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M9 9L4 4M4 4V8M4 4H8" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M15 9L20 4M20 4V8M20 4H16" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M9 15L4 20M4 20V16M4 20H8" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M15 15L20 20M20 20V16M20 20H16" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "github": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M16 22.0268V19.1568C16.0375 18.68 15.9731 18.2006 15.811 17.7506C15.6489 17.3006 15.3929 16.8902 15.06 16.5468C18.2 16.1968 21.5 15.0068 21.5 9.54679C21.4997 8.15062 20.9627 6.80799 20 5.79679C20.4558 4.5753 20.4236 3.22514 19.91 2.02679C19.91 2.02679 18.73 1.67679 16 3.50679C13.708 2.88561 11.292 2.88561 8.99999 3.50679C6.26999 1.67679 5.08999 2.02679 5.08999 2.02679C4.57636 3.22514 4.54413 4.5753 4.99999 5.79679C4.03011 6.81549 3.49251 8.17026 3.49999 9.57679C3.49999 14.9968 6.79998 16.1868 9.93998 16.5768C9.61098 16.9168 9.35725 17.3222 9.19529 17.7667C9.03334 18.2112 8.96679 18.6849 8.99999 19.1568V22.0268" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M9 20.0267C6 20.9999 3.5 20.0267 2 17.0267" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "telegram" : f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M21 5L2 12.5L9 13.5M21 5L18.5 20L9 13.5M21 5L9 13.5M9 13.5V19L12.2488 15.7229" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "spinner" : f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M22 12C22 17.5228 17.5228 22 12 22C6.47715 22 2 17.5228 2 12C2 6.47715 6.47715 2 12 2" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M13 6.5C16.1338 6.5 17.5 5.18153 17.5 2C17.5 5.18153 18.8567 6.5 22 6.5C18.8567 6.5 17.5 7.85669 17.5 11C17.5 7.85669 16.1338 6.5 13 6.5Z" stroke="{ACCENT}" stroke-linejoin="round"/>
</svg>""",
    "login" : f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M19 12H12M12 12L15 15M12 12L15 9" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M19 6V5C19 3.89543 18.1046 3 17 3H7C5.89543 3 5 3.89543 5 5V19C5 20.1046 5.89543 21 7 21H17C18.1046 21 19 20.1046 19 19V18" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "logout" : f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M12 12H19M19 12L16 15M19 12L16 9" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M19 6V5C19 3.89543 18.1046 3 17 3H7C5.89543 3 5 3.89543 5 5V19C5 20.1046 5.89543 21 7 21H17C18.1046 21 19 20.1046 19 19V18" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "profile" : f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M4.271 18.3457C4.271 18.3457 6.50002 15.5 12 15.5C17.5 15.5 19.7291 18.3457 19.7291 18.3457" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 12C13.6569 12 15 10.6569 15 9C15 7.34315 13.6569 6 12 6C10.3431 6 9 7.34315 9 9C9 10.6569 10.3431 12 12 12Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "win" : f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M4 16.9865V7.01353C4 6.71792 4.21531 6.46636 4.50737 6.42072L19.3074 4.10822C19.6713 4.05137 20 4.33273 20 4.70103V19.299C20 19.6673 19.6713 19.9486 19.3074 19.8918L4.50737 17.5793C4.21531 17.5336 4 17.2821 4 16.9865Z" stroke="{ACCENT}" />
<path d="M4 12H20" stroke="{ACCENT}" />
<path d="M10.5 5.5V18.5" stroke="{ACCENT}" />
</svg>""", # icono del checkbox windows
    "linux" : f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M2.5 20C3.5 20 4.5 19.2 4.5 18C4.5 16.8 4.5 13.3333 4.5 11C4.5 7.5 7.6 4 12 4" stroke="{ACCENT}"  stroke-linecap="round"/>
<path d="M21.5 20C20.5 20 19.5 19.2 19.5 18V11C19.5 7.5 16.4 4 12 4" stroke="{ACCENT}"  stroke-linecap="round"/>
<path d="M12 19C14.7614 19 17 17.8807 17 16.5C17 15.1193 14.7614 14 12 14C9.23858 14 7 15.1193 7 16.5C7 17.8807 9.23858 19 12 19Z" stroke="{ACCENT}"  stroke-linecap="round" stroke-linejoin="round"/>
<path d="M7.75036 15C7.28731 14.3647 7 13.4793 7 12.5C7 10.567 8.11929 9 9.5 9C10.8807 9 12 10.567 12 12.5C12 12.9554 11.9379 13.3904 11.8249 13.7895" stroke="{ACCENT}"  stroke-linecap="round" stroke-linejoin="round"/>
<path d="M16.2496 15C16.7127 14.3647 17 13.4793 17 12.5C17 10.567 15.8807 9 14.5 9C13.1193 9 12 10.567 12 12.5C12 12.9554 12.0621 13.3904 12.1751 13.7895" stroke="{ACCENT}"  stroke-linecap="round" stroke-linejoin="round"/>
<path d="M9.5 12V14" stroke="{ACCENT}"  stroke-linecap="round" stroke-linejoin="round"/>
<path d="M14.5 12V14" stroke="{ACCENT}"  stroke-linecap="round" stroke-linejoin="round"/>
</svg>""", # icono del checkbox linux
    "alphacube" : f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M3.52844 7.29346L9 10.3332" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M22 2L20 2M12 12L12 10C12 6.45478 14.3061 3.44817 17.5 2.39838" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M22 12L20 12M12 22L12 20C12 16.4548 14.3061 13.4482 17.5 12.3984" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 22L3.30861 17.1715C3.11813 17.0656 3 16.8649 3 16.647L2.99998 7.35304C2.99998 7.13514 3.11812 6.93437 3.3086 6.82855L11.7086 2.16188C11.8898 2.06121 12.1102 2.06121 12.2914 2.16188L15 3.66667" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 11.9999L3.52842 7.29346" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 21L12 12" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M15 13.5L15 4" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""", # icono del checkbox alphacube
    "sandbox" : f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M3 19V5C3 3.89543 3.89543 3 5 3H19C20.1046 3 21 3.89543 21 5V19C21 20.1046 20.1046 21 19 21H5C3.89543 21 3 20.1046 3 19Z" stroke="{ACCENT}"/>
<path d="M10 15C8.34315 15 7 13.6569 7 12C7 10.3431 8.34315 9 10 9C11.6569 9 13 10.3431 13 12C13 13.6569 11.6569 15 10 15Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M18 14L18 10" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12.5 9.5L13.5 8.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M7.5 9.5L6.5 8.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M6.5 15.5L7.5 14.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M13.5 15.5L12.5 14.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2 8L3 8" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2 6L3 6" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3 16H2" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3 18H2" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""", # icono del checkbox Sandbox
    "sb_back" : f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M3 19V5C3 3.89543 3.89543 3 5 3H12C13.1046 3 14 3.89543 14 5V19C14 20.1046 13.1046 21 12 21H5C3.89543 21 3 20.1046 3 19Z" stroke="{ACCENT}"/>
<path d="M12 3H19C20.1046 3 21 3.89543 21 5V5.5M12 21H19C20.1046 21 21 20.1046 21 19V18.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M8.5 15C7.67157 15 7 13.6569 7 12C7 10.3431 7.67157 9 8.5 9C9.32843 9 10 10.3431 10 12C10 13.6569 9.32843 15 8.5 15Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M9.5 9.5L10.5 8.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M7.5 9.5L6.5 8.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M6.5 15.5L7.5 14.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M10.5 15.5L9.5 14.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2 8L3 8" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2 6L3 6" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3 16H2" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3 18H2" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M22 12H15M15 12L18.5 8.5M15 12L18.5 15.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""", #boton atras del sandbox
    "sb_continue" : f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M3 19V5C3 3.89543 3.89543 3 5 3H12C13.1046 3 14 3.89543 14 5V19C14 20.1046 13.1046 21 12 21H5C3.89543 21 3 20.1046 3 19Z" stroke="{ACCENT}"/>
<path d="M12 3H19C20.1046 3 21 3.89543 21 5V5.5M12 21H19C20.1046 21 21 20.1046 21 19V18.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M8.5 15C7.67157 15 7 13.6569 7 12C7 10.3431 7.67157 9 8.5 9C9.32843 9 10 10.3431 10 12C10 13.6569 9.32843 15 8.5 15Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M9.5 9.5L10.5 8.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M7.5 9.5L6.5 8.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M6.5 15.5L7.5 14.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M10.5 15.5L9.5 14.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2 8L3 8" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M2 6L3 6" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3 16H2" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M3 18H2" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M15 12H22M22 12L18.5 8.5M22 12L18.5 15.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""", #boton continuar del sandbox
    "aide": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<rect x="4" y="7" width="16" height="12" rx="3" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 3V7M9 12H9.01M15 12H15.01M9 16H15" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "help": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<circle cx="12" cy="12" r="9" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M9.6 9.3C9.6 7.9 10.7 6.9 12 6.9C13.3 6.9 14.4 7.9 14.4 9.3C14.4 11.1 12 11.5 12 13.4" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 16.9H12.01" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "report": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M8 9C8 6.79086 9.79086 5 12 5C14.2091 5 16 6.79086 16 9V15C16 17.2091 14.2091 19 12 19C9.79086 19 8 17.2091 8 15V9Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12 5V3M9.5 6.5L8 5M14.5 6.5L16 5M8 11H4M8 14H4.5M8 17L5 18.5M16 11H20M16 14H19.5M16 17L19 18.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "shield" : f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M5 18L3.13036 4.91253C3.05646 4.39524 3.39389 3.91247 3.90398 3.79912L11.5661 2.09641C11.8519 2.03291 12.1481 2.03291 12.4339 2.09641L20.096 3.79912C20.6061 3.91247 20.9435 4.39524 20.8696 4.91252L19 18C18.9293 18.495 18.5 21.5 12 21.5C5.5 21.5 5.07071 18.495 5 18Z" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""" , #header "proc" en el recuadro de sandbox
    "right" : f"""<svg width="64" height="64" viewBox="0 0 24 24" stroke-width="1.5" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M3 12L21 12M21 12L12.5 3.5M21 12L12.5 20.5" stroke="{ACCENT}" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
}


#: Iconos de tipo para las notificaciones (issue #90): círculo relleno del
#: color del aviso con el glifo en blanco. Se dibujan como SVG para que no
#: dependan de la fuente de emojis del sistema, que cambia entre plataformas.
NOTIFICATION_TYPE_ICONS = {
    "info": (
        '<circle cx="12" cy="12" r="10.5" fill="{color}"/>',
        '<circle cx="12" cy="7.6" r="1.35" fill="#ffffff"/>'
        '<path d="M12 10.8V16.8" stroke="#ffffff" stroke-width="2.2"'
        ' stroke-linecap="round"/>',
    ),
    "question": (
        '<circle cx="12" cy="12" r="10.5" fill="{color}"/>',
        '<path d="M9.4 9.2C9.4 7.6 10.5 6.6 12 6.6s2.6 1 2.6 2.6'
        'c0 1.7-2.6 2-2.6 3.9" stroke="#ffffff" stroke-width="2.1"'
        ' fill="none" stroke-linecap="round"/>'
        '<circle cx="12" cy="17" r="1.3" fill="#ffffff"/>',
    ),
    "warning": (
        '<path d="M12 2.8 22 21H2Z" fill="{color}" stroke="{color}"'
        ' stroke-width="1.2" stroke-linejoin="round"/>',
        '<path d="M12 9V14.2" stroke="#ffffff" stroke-width="2.2"'
        ' stroke-linecap="round"/>'
        '<circle cx="12" cy="17.4" r="1.25" fill="#ffffff"/>',
    ),
    "error": (
        '<circle cx="12" cy="12" r="10.5" fill="{color}"/>',
        '<path d="M8.6 8.6 15.4 15.4M15.4 8.6 8.6 15.4" stroke="#ffffff"'
        ' stroke-width="2.2" stroke-linecap="round"/>',
    ),
    "success": (
        '<circle cx="12" cy="12" r="10.5" fill="{color}"/>',
        '<path d="M7.2 12.4 10.6 15.8 16.9 8.6" stroke="#ffffff"'
        ' stroke-width="2.3" fill="none" stroke-linecap="round"'
        ' stroke-linejoin="round"/>',
    ),
}


def notification_type_svg(notification_type: str, color: str = ACCENT) -> str:
    """SVG del icono de tipo de una notificación, con *color* de relleno."""
    shape, glyph = NOTIFICATION_TYPE_ICONS.get(
        notification_type, NOTIFICATION_TYPE_ICONS["info"]
    )
    return (
        '<svg width="64" height="64" viewBox="0 0 24 24" fill="none"'
        ' xmlns="http://www.w3.org/2000/svg">'
        + shape.format(color=color or ACCENT)
        + glyph
        + "</svg>"
    )


def notification_type_pixmap(
    notification_type: str, size: int = 24, color: str = ACCENT
) -> 'QPixmap':
    """Pixmap del icono de tipo de una notificación."""
    return svg_to_pixmap(
        notification_type_svg(notification_type, color), size
    )


def icon_button(btn, key: str, size: int = 18) -> None:
    """Asigna icono a un QPushButton."""
    btn.setIcon(get_icon(key, size, dark=theme_is_dark()))
    btn.setIconSize(QSize(size, size))


def _with_color(svg: str, color: str) -> str:
    """Sustituye el color incrustado de un SVG por *color*."""
    if not color:
        return svg
    return svg.replace(ACCENT, color)


def svg_to_pixmap(svg_data: str, size: int = 24) -> 'QPixmap':
    try:
        renderer = QSvgRenderer(QByteArray(svg_data.encode("utf-8")))
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        return pixmap
    except Exception as e:
        print(f"Warning: Could not create pixmap from SVG: {e}")
        # Retornar un pixmap vacío como fallback
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        return pixmap


def circular_pixmap(pixmap: 'QPixmap', size: int) -> 'QPixmap':
    """Recorta *pixmap* en un círculo de *size* px.

    El ``border-radius`` del QSS no recorta el ``pixmap`` de un ``QLabel`` (sólo
    el fondo del widget), así que las fotos de perfil salían cuadradas. Aquí se
    enmascara el bitmap para que el avatar quede redondo de verdad.
    """
    if not PYQT6_AVAILABLE or pixmap.isNull() or size <= 0:
        return QPixmap()
    try:
        from PyQt6.QtGui import QPainterPath

        scaled = pixmap.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        rounded = QPixmap(size, size)
        rounded.fill(Qt.GlobalColor.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        path = QPainterPath()
        path.addEllipse(0, 0, size, size)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, scaled)
        painter.end()
        return rounded
    except Exception as e:
        print(f"Warning: Could not mask pixmap: {e}")
        return QPixmap()


def svg_to_icon(svg_data: str, size: int = 24) -> 'QIcon':
    try:
        return QIcon(svg_to_pixmap(svg_data, size))
    except Exception as e:
        print(f"Warning: Could not create icon from SVG: {e}")
        return QIcon()


#: Aplicación a la que pertenece la caché de pixmaps. Si se destruye y se crea
#: otra (tests), los ``QPixmap`` guardados dejan de ser válidos y la caché se
#: vacía: un ``weakref`` evita retener viva la ``QApplication`` anterior.
_icon_cache_app = None


def _icon_cache_key(key: str, size: int, dark: Optional[bool]) -> str:
    theme = "original" if dark is None else ("dark" if dark else "light")
    return f"pm-sidebar-icon:{key}:{int(size)}:{theme}"


def _prepare_icon_cache(app) -> None:
    global _icon_cache_app
    if _icon_cache_app is None:
        _icon_cache_app = weakref.ref(app)
        return
    if _icon_cache_app() is app:
        return
    QPixmapCache.clear()
    _icon_cache_app = weakref.ref(app)


def get_sidebar_icon(key: str, size: int = 24, dark: Optional[bool] = None) -> 'QIcon':
    """Icono de la barra lateral, con color según el tema.

    ``dark=None`` conserva el color original del SVG (blanco). Con ``dark``
    booleano se pinta con el gris de la barra lateral; el tono es el mismo en
    ambos temas (ver ``SIDEBAR_TEXT_GRAY``), de modo que el icono nunca
    desaparece sobre el fondo claro.

    El renderizado SVG se cachea en ``QPixmapCache``: el arranque pide los
    mismos iconos para el sidebar y las barras de acción, y cada cambio de tema
    vuelve a pedirlos todos. Qt gestiona la vida útil de la caché, así que no
    quedan ``QPixmap`` colgando entre aplicaciones de prueba.
    """
    svg = ICONS_SVG.get(key, ICONS_SVG["about"])
    if dark is not None:
        color = SIDEBAR_ICON_DARK if dark else SIDEBAR_ICON_LIGHT
        svg = _with_color(svg, color)
    app = QGuiApplication.instance() if PYQT6_AVAILABLE else None
    if app is None:
        return svg_to_icon(svg, size)
    _prepare_icon_cache(app)
    cache_key = _icon_cache_key(key, size, dark)
    cached = QPixmapCache.find(cache_key)
    if cached is not None and not cached.isNull():
        return QIcon(cached)
    pixmap = svg_to_pixmap(svg, size)
    if not pixmap.isNull():
        QPixmapCache.insert(cache_key, pixmap)
    return QIcon(pixmap)


def get_icon(key: str, size: int = 24, dark: Optional[bool] = None) -> 'QIcon':
    return get_sidebar_icon(key, size, dark=dark)
