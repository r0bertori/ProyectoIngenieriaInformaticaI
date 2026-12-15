"""Representación visual 2.5D isométrica e interactiva de la calle del bar.

La maqueta física es un hexágono que representa una calle: una acera con dos edificios
de relleno, la carretera en medio y otra acera con dos bares de relleno y el Bar de Moe
(un local cuadrado con todos los sensores S01-S11).

Autor: Roberto | Historia: [Maqueta Visual 2.5D - El Bar de Moe]
Ejecución directa: python src/view/maqueta_bar_view.py
"""

import math
from pathlib import Path
import sys

# Permite ejecutar el archivo directamente (python src/view/maqueta_bar_view.py)
# o importarlo desde src/ (from view.maqueta_bar_view import VentanaMaquetaBar).
SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from model.aviso_energetico import AvisoEnergetico
from model.control_energetico import ControlEnergetico
from rutas import QSS_PATH


# Metadatos descriptivos para el tooltip al pasar el ratón por cada elemento.
ELEMENTOS_MAQUETA = {
    "maqueta_calle": {
        "nombre": "Maqueta Hexagonal de la Calle",
        "tipo": "Maqueta física · calle con 2 aceras y carretera",
        "resumen": (
            "Base hexagonal de la maqueta. Representa la calle donde está el bar: "
            "una acera con dos edificios, la carretera en medio y la otra acera "
            "con dos bares vecinos y el Bar de Moe."
        ),
    },
    "estructura_bar": {
        "nombre": "Estructura del Bar de Moe",
        "tipo": "Local cuadrado · barra, mesas, máquinas y accesos",
        "resumen": (
            "Planta cuadrada del bar. Organiza las zonas del local (barra, mesas, "
            "máquinas y accesos) con frontal rebajado para inspeccionar el interior."
        ),
    },
    "edificio_relleno": {
        "nombre": "Edificio Residencial (relleno)",
        "tipo": "Elemento decorativo · sin sensores",
        "resumen": (
            "Edificio de viviendas que completa la acera de enfrente. No forma "
            "parte del sistema: solo da contexto urbano a la maqueta."
        ),
    },
    "bar_relleno": {
        "nombre": "Bar vecino (relleno)",
        "tipo": "Elemento decorativo · sin sensores",
        "resumen": (
            "Local de hostelería de la misma acera que el Bar de Moe. No tiene "
            "sensores: solo da contexto urbano a la maqueta."
        ),
    },
    "entrada_aforo": {
        "nombre": "Acceso Principal y Sensor S01 (Aforo)",
        "tipo": "Sensor S01 · 2x barrera IR",
        "resumen": (
            "Puerta de entrada/salida con doble sensor infrarrojo que cuenta las "
            "personas dentro del local y envía el aforo al Ayuntamiento."
        ),
    },
    "barra_alcohol": {
        "nombre": "Barra del Bar y Sensor S08 (Alcohol)",
        "tipo": "Sensor S08 · Pulsador / caudalímetro",
        "resumen": (
            "Zona de barra con taburetes y tiradores. Registra las consumiciones "
            "dispensadas y aloja el cuadro principal de control."
        ),
    },
    "zona_mesas": {
        "nombre": "Zona de Mesas y Sensor S04 (Ruido)",
        "tipo": "Sensor S04 · Micrófono KY-038 / MAX4466",
        "resumen": (
            "Área central de clientes con mesas y sillas. Monitoriza el nivel "
            "sonoro en dB para detectar exceso de ruido."
        ),
    },
    "maquinas_recreativas": {
        "nombre": "Máquina de Tabaco y Tragaperras (S09)",
        "tipo": "Sensor S09 · Reed de puerta + vibración",
        "resumen": (
            "Controla el nivel de recaudación (%) y detecta aperturas o "
            "manipulaciones para avisar cuando requieren vaciado."
        ),
    },
    "terraza_exterior": {
        "nombre": "Terraza Exterior y Sensor S05",
        "tipo": "Sensor S05 · Interruptor / reed magnético",
        "resumen": (
            "Plataforma exterior anexa al hexágono con mesas y sombrilla. "
            "Informa al Ayuntamiento si la terraza está Abierta o Cerrada."
        ),
    },
    "climatizacion_dht": {
        "nombre": "Climatización y Sensor S10 (Temp/Humedad)",
        "tipo": "Actuador HVAC + Sensor S10 (DHT22)",
        "resumen": (
            "Mide temperatura y humedad interior y regula automáticamente la "
            "consigna térmica cuando llegan avisos energéticos."
        ),
    },
    "iluminacion_esencial": {
        "nombre": "Iluminación Esencial",
        "tipo": "Actuador · Circuito prioritario",
        "resumen": (
            "Focos de seguridad en barra y salida. Permanece siempre encendida "
            "incluso durante restricciones energéticas críticas."
        ),
    },
    "iluminacion_no_esencial": {
        "nombre": "Iluminación No Esencial y Decorativa",
        "tipo": "Actuador · Circuito regulable",
        "resumen": (
            "Tiras LED ambientales, neones y focos decorativos de mesas/terraza. "
            "Se apaga automáticamente ante avisos de pico de demanda."
        ),
    },
    "sensores_aire": {
        "nombre": "Sensores de Aire: S02 (Humo) y S03 (CO2)",
        "tipo": "Sensores S02 (MQ-2) + S03 (MQ-135 / MH-Z19)",
        "resumen": (
            "Vigilancia de calidad del aire en altura: detecta presencia de humo "
            "y mide concentración de CO2 (umbral de alerta 800 ppm)."
        ),
    },
    "cuadro_consumo": {
        "nombre": "Cuadro Eléctrico y Sensor S07 (Consumo)",
        "tipo": "Sensor S07 · Medidor INA219 (kW)",
        "resumen": (
            "Mide la potencia eléctrica instantánea del bar en kW para verificar "
            "la reducción de consumo tras aplicar restricciones."
        ),
    },
    "contenedor_residuos": {
        "nombre": "Contenedor Exterior y Sensor S06",
        "tipo": "Sensor S06 · Ultrasonidos HC-SR04",
        "resumen": (
            "Contenedor municipal junto al lateral de servicio. Mide el porcentaje "
            "de llenado para optimizar la recogida del Ayuntamiento."
        ),
    },
    "boton_sos": {
        "nombre": "Botón de Emergencia SOS (S11)",
        "tipo": "Sensor S11 · Pulsador de alerta",
        "resumen": (
            "Pulsador de emergencia tras la barra que envía un aviso inmediato a "
            "Comisaría y Hospital ante incidencias."
        ),
    },
}


# ---- Geometría de la calle (unidades del modelo) ----
# La carretera corre a lo largo del eje Y. La acera del Bar de Moe queda a la izquierda
# (x < 0) y la de los edificios a la derecha. Todo debe caber dentro del hexágono.
RADIO_CALLE = 12.5        # hexágono de la calle (suelo)
RADIO_PLINTO = 13.1       # base física de la maqueta, algo mayor que la calle
RADIO_EDIFICIOS = 11.7    # límite interior para que los edificios no se salgan del suelo

SEMILADO_BAR = 4.1        # semilado del suelo cuadrado del bar (en coordenadas locales)
K_BAR = 0.9               # escala del bar respecto a la calle (los vecinos son más pequeños)
BAR_X, BAR_Y = -6.4, 2.5  # posición del centro del bar en la calle

MARCO_MUNDO = (0.0, 0.0, 1.0)         # (origen x, origen y, escala)
MARCO_BAR = (BAR_X, BAR_Y, K_BAR)     # el bar se dibuja en coordenadas locales propias

ACERA_IZQ = (BAR_X + K_BAR * SEMILADO_BAR, -0.5)   # (x0, x1), junto al Bar de Moe
CARRETERA = (-0.5, 2.7)
ACERA_DER = (2.7, 3.8)
CARRETERA_EJE_X = (CARRETERA[0] + CARRETERA[1]) * 0.5

# Relleno urbano: rect = (x0, x1, y0, y1). Se recorta contra el hexágono al dibujar.
EDIFICIOS_RELLENO = (
    {"id": "edificio_relleno", "nombre": "Edificio Resi 1", "estilo": "residencial",
     "rect": (4.2, 9.9, -8.8, -1.4), "altura": 2.5, "color": "#46567B"},
    {"id": "edificio_relleno", "nombre": "Edificio Resi 2", "estilo": "residencial",
     "rect": (4.2, 9.9, -0.4, 7.0), "altura": 2.1, "color": "#4F5F85"},
    {"id": "bar_relleno", "nombre": "Bar Default", "estilo": "bar",
     "rect": (-9.7, ACERA_IZQ[0], -5.5, -2.5), "altura": 1.35, "color": "#3C4E78",
     "toldo": "#4e78b9"},
    {"id": "bar_relleno", "nombre": "Bar Restaurante", "estilo": "bar",
     "rect": (-9.7, ACERA_IZQ[0], -9.0, -6.1), "altura": 1.35, "color": "#4A4A72",
     "toldo": "#3FB68B"},
)


class MaquetaBarWidget(QWidget):
    """Lienzo 2.5D isométrico con detección de hover y estado en tiempo real."""

    def __init__(self, control_energetico=None, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(760, 560)

        self.control = control_energetico or ControlEnergetico()
        self.nivel_aviso = "normal"
        self.terraza_abierta = True
        self.aforo_actual = 28
        self.aforo_maximo = 60
        self.mostrar_etiquetas = True
        # Vista: calle completa o enfocada en el Bar de Moe, con zoom con la rueda del ratón.
        self.enfocar_bar = False
        self.zoom = 1.0
        self._marco = MARCO_MUNDO

        # Ángulo de cámara en grados para rotar la maqueta libremente.
        self.angulo_camara = 24.0
        self._arrastrando = False
        self._ultimo_x = 0.0

        # Hitboxes ordenadas de fondo a frente; se busca al revés para coger lo superior.
        self._hitboxes = []
        self._hover_id = None
        self._fijado_id = None
        self._pos_raton = QPointF(0, 0)
        self._fase_anim = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._avanzar_animacion)
        self._timer.start(70)

        self.on_seleccion_cambiada = None
        self.on_angulo_cambiado = None
        self.on_zoom_cambiado = None

    def _avanzar_animacion(self):
        self._fase_anim = (self._fase_anim + 0.14) % (2.0 * math.pi)
        self.update()

    # ---- Estado externo / controles ----
    def aplicar_nivel_aviso(self, nivel):
        """Aplica una consigna simulada del Ayuntamiento sobre ControlEnergetico."""
        consignas = {
            "normal": AvisoEnergetico("AV-SIM-1", "2026-12-05", "normal", False, False, None),
            "moderado": AvisoEnergetico("AV-SIM-2", "2026-12-05", "moderado", True, True, 23.5),
            "alto": AvisoEnergetico("AV-SIM-3", "2026-12-05", "alto", True, True, 24.0),
            "critico": AvisoEnergetico("AV-SIM-4", "2026-12-05", "critico", True, True, None),
        }
        aviso = consignas.get(nivel, consignas["normal"])
        self.nivel_aviso = aviso.nivel_restriccion
        self.control.controlar_iluminacion(
            esencial=True,
            no_esencial=not aviso.apagar_iluminacion_no_esencial,
        )
        if aviso.limitar_climatizacion:
            if aviso.temperatura_objetivo is not None:
                self.control.controlar_climatizacion(
                    encendida=True,
                    temperatura=aviso.temperatura_objetivo,
                )
            else:
                self.control.controlar_climatizacion(encendida=False)
        else:
            self.control.controlar_climatizacion(encendida=True, temperatura=22.0)
        self.update()
        self._notificar_seleccion()

    def set_terraza_abierta(self, abierta):
        self.terraza_abierta = bool(abierta)
        self.update()
        self._notificar_seleccion()

    def set_aforo(self, aforo):
        self.aforo_actual = max(0, int(aforo))
        self.update()
        self._notificar_seleccion()

    def set_angulo_camara(self, grados):
        self.angulo_camara = float(grados) % 360.0
        if callable(self.on_angulo_cambiado):
            self.on_angulo_cambiado(self.angulo_camara)
        self.update()

    def set_mostrar_etiquetas(self, visible):
        self.mostrar_etiquetas = bool(visible)
        self.update()

    def set_enfocar_bar(self, enfocar):
        self.enfocar_bar = bool(enfocar)
        self.update()

    def set_zoom(self, zoom):
        self.zoom = max(0.7, min(3.2, float(zoom)))
        self.update()

    def restablecer_vista(self):
        self.enfocar_bar = False
        self.zoom = 1.0
        self.set_angulo_camara(24.0)

    def elemento_activo(self):
        return self._hover_id or self._fijado_id

    def estado_texto_elemento(self, elem_id):
        """Devuelve una línea de estado dinámico para el elemento indicado."""
        est = self.control.obtener_estado()
        if elem_id == "iluminacion_esencial":
            return "Estado: SIEMPRE ACTIVA (circuito prioritario)"
        if elem_id == "iluminacion_no_esencial":
            on = est["iluminacion"]["no_esencial"]
            return (
                "Estado: ENCENDIDA (consumo normal)"
                if on
                else f"Estado: APAGADA por aviso ({self.nivel_aviso})"
            )
        if elem_id == "climatizacion_dht":
            clima = est["climatizacion"]
            if not clima["encendida"]:
                return f"Estado: APAGADA por restricción ({self.nivel_aviso})"
            return f"Estado: ENCENDIDA · Consigna {clima['temperatura_objetivo']:.1f} °C"
        if elem_id == "terraza_exterior":
            return f"Estado S05: {'ABIERTA' if self.terraza_abierta else 'CERRADA'}"
        if elem_id == "entrada_aforo":
            alerta = " (EXCESO DE AFORO)" if self.aforo_actual > self.aforo_maximo else ""
            return f"Aforo S01: {self.aforo_actual} / {self.aforo_maximo} personas{alerta}"
        if elem_id == "cuadro_consumo":
            kw = 1.6
            if est["iluminacion"]["no_esencial"]:
                kw += 0.9
            if est["climatizacion"]["encendida"]:
                kw += 1.4 if est["climatizacion"]["temperatura_objetivo"] <= 22.0 else 0.9
            return f"Potencia estimada S07: {kw:.1f} kW (nivel {self.nivel_aviso})"
        if elem_id in ("maqueta_calle", "estructura_bar"):
            return f"Consigna activa: {self.nivel_aviso.upper()} · Rotación {self.angulo_camara:.0f}°"
        if elem_id in ("edificio_relleno", "bar_relleno"):
            return "Estado: Decorativo (sin sensores)"
        return "Estado: Operativo en simulación"

    # ---- Proyección 3D -> 2D isométrica ----
    def _proyectar(self, x, y, z, cx, cy, escala):
        # El marco activo coloca y escala un grupo de objetos (p. ej. el bar dentro de la calle).
        ox, oy, k = self._marco
        x, y, z = ox + k * x, oy + k * y, k * z
        rad = math.radians(self.angulo_camara)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        xr = x * cos_a - y * sin_a
        yr = x * sin_a + y * cos_a

        # Proyección isométrica clásica (30 grados)
        iso_x = (xr - yr) * 0.8660254
        iso_y = (xr + yr) * 0.48 - z
        return QPointF(cx + iso_x * escala, cy + iso_y * escala)

    def _profundidad(self, x, y, z=0.0):
        rad = math.radians(self.angulo_camara)
        xr = x * math.cos(rad) - y * math.sin(rad)
        yr = x * math.sin(rad) + y * math.cos(rad)
        return (xr + yr) + z * 0.01

    def _poligono(self, puntos_3d, cx, cy, escala):
        return QPolygonF([self._proyectar(x, y, z, cx, cy, escala) for x, y, z in puntos_3d])

    @staticmethod
    def _color_ajustado(color_hex, factor):
        c = QColor(color_hex)
        r = max(0, min(255, int(c.red() * factor)))
        g = max(0, min(255, int(c.green() * factor)))
        b = max(0, min(255, int(c.blue() * factor)))
        return QColor(r, g, b, c.alpha())

    def _dibujar_prisma(
        self,
        painter,
        cx,
        cy,
        escala,
        verts_2d,
        z0,
        z1,
        color_techo,
        color_borde="#1C2D4F",
        elem_id=None,
        resaltar=False,
    ):
        """Dibuja un prisma extruido de z0 a z1 ordenando sus caras laterales visibles."""
        n = len(verts_2d)
        caras = []
        for i in range(n):
            x1, y1 = verts_2d[i]
            x2, y2 = verts_2d[(i + 1) % n]
            mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            # Normal exterior aproximada para sombreado direccional
            dx, dy = x2 - x1, y2 - y1
            largo = math.hypot(dx, dy) or 1.0
            nx, ny = dy / largo, -dx / largo
            rad = math.radians(self.angulo_camara)
            vx = nx * math.cos(rad) - ny * math.sin(rad)
            vy = nx * math.sin(rad) + ny * math.cos(rad)
            visibilidad = vx + vy
            if visibilidad > -0.15:
                sombra = 0.68 + 0.16 * max(-1.0, min(1.0, vx - vy))
                caras.append((
                    self._profundidad(mx, my, (z0 + z1) * 0.5),
                    [(x1, y1, z0), (x2, y2, z0), (x2, y2, z1), (x1, y1, z1)],
                    self._color_ajustado(color_techo, sombra),
                ))

        caras.sort(key=lambda item: item[0])
        borde = QColor("#dca135") if resaltar else QColor(color_borde)
        grosor = 2.2 if resaltar else 1.1

        poligonos_hit = []
        for _, pts, col in caras:
            poly = self._poligono(pts, cx, cy, escala)
            painter.setPen(QPen(borde, grosor))
            painter.setBrush(QBrush(col))
            painter.drawPolygon(poly)
            poligonos_hit.append(poly)

        tapa_pts = [(x, y, z1) for x, y in verts_2d]
        poly_tapa = self._poligono(tapa_pts, cx, cy, escala)
        painter.setPen(QPen(borde, grosor))
        painter.setBrush(QBrush(QColor(color_techo)))
        painter.drawPolygon(poly_tapa)
        poligonos_hit.append(poly_tapa)

        if elem_id:
            for poly in poligonos_hit:
                self._hitboxes.append((elem_id, poly))

    @staticmethod
    def _caja_2d(cx0, cy0, w, h):
        hw, hh = w * 0.5, h * 0.5
        return [
            (cx0 - hw, cy0 - hh),
            (cx0 + hw, cy0 - hh),
            (cx0 + hw, cy0 + hh),
            (cx0 - hw, cy0 + hh),
        ]

    @staticmethod
    def _hexagono_2d(radio, rot_deg=0.0):
        pts = []
        for k in range(6):
            ang = math.radians(k * 60.0 + rot_deg)
            pts.append((radio * math.cos(ang), radio * math.sin(ang)))
        return pts

    @staticmethod
    def _recortar_poligono(poligono, recorte):
        """Recorta un polígono (antihorario) contra otro convexo (Sutherland-Hodgman)."""
        def interseccion(p, q, a, b):
            x1, y1, x2, y2 = p[0], p[1], q[0], q[1]
            x3, y3, x4, y4 = a[0], a[1], b[0], b[1]
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if abs(den) < 1e-12:
                return q
            t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
            return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

        salida = list(poligono)
        for i in range(len(recorte)):
            a, b = recorte[i], recorte[(i + 1) % len(recorte)]

            def dentro(p):
                return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9

            entrada, salida = salida, []
            if not entrada:
                break
            previo = entrada[-1]
            for actual in entrada:
                if dentro(actual):
                    if not dentro(previo):
                        salida.append(interseccion(previo, actual, a, b))
                    salida.append(actual)
                elif dentro(previo):
                    salida.append(interseccion(previo, actual, a, b))
                previo = actual
        # Elimina vértices repetidos que dejarían aristas de longitud cero.
        limpio = []
        for p in salida:
            if not limpio or math.hypot(p[0] - limpio[-1][0], p[1] - limpio[-1][1]) > 1e-6:
                limpio.append(p)
        if len(limpio) > 1 and math.hypot(limpio[0][0] - limpio[-1][0], limpio[0][1] - limpio[-1][1]) <= 1e-6:
            limpio.pop()
        return limpio

    @staticmethod
    def _rect_2d(x0, x1, y0, y1):
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

    # ---- Dibujado completo de la escena 2.5D ----
    def _escala_vista(self, w, h):
        if self.enfocar_bar:
            base = min(w, h) * 0.062
        else:
            # Encaja toda la calle hexagonal en el lienzo (constante al rotar la cámara).
            base = min(w / 32.4, h / 21.5)
        return base * self.zoom

    def _centro_pantalla(self, w, h, escala):
        """Devuelve la posición en pantalla del origen del mundo para centrar la vista."""
        fx, fy = (BAR_X + 0.9, BAR_Y) if self.enfocar_bar else (0.0, 0.0)
        previo, self._marco = self._marco, MARCO_MUNDO
        p = self._proyectar(fx, fy, 0.0, 0.0, 0.0, escala)
        self._marco = previo
        return w * 0.5 - p.x(), h * 0.57 - p.y()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        escala = self._escala_vista(w, h)
        cx, cy = self._centro_pantalla(w, h, escala)

        self._hitboxes = []
        self._marco = MARCO_MUNDO
        activo = self.elemento_activo()
        est = self.control.obtener_estado()
        luz_no_esencial = est["iluminacion"]["no_esencial"]
        clima_on = est["climatizacion"]["encendida"]
        temp_obj = est["climatizacion"]["temperatura_objetivo"]

        # Fondo limpio de taller/tablero
        painter.fillRect(self.rect(), QColor("#0B1426"))
        self._dibujar_rejilla_fondo(painter, cx, cy, escala)

        # 1. Maqueta hexagonal de la calle: base, aceras, carretera y marcas viales
        self._dibujar_base_calle(painter, cx, cy, escala, activo)

        # 2. Bloques de la calle ordenados por profundidad (cada uno ocupa su propia parcela)
        bloques = [(
            self._profundidad(BAR_X + 0.9, BAR_Y),
            lambda: self._dibujar_bar_de_moe(
                painter, cx, cy, escala, activo, luz_no_esencial, clima_on, temp_obj
            ),
        )]
        for edif in EDIFICIOS_RELLENO:
            x0, x1, y0, y1 = edif["rect"]
            bloques.append((
                self._profundidad((x0 + x1) * 0.5, (y0 + y1) * 0.5),
                lambda e=edif: self._dibujar_edificio_relleno(painter, cx, cy, escala, e, activo),
            ))
        bloques.sort(key=lambda item: item[0])
        for _, fn_dibujar in bloques:
            fn_dibujar()

        # 3. Rótulos de los locales (encima de todo para que se lean siempre)
        for edif in EDIFICIOS_RELLENO:
            x0, x1, y0, y1 = edif["rect"]
            self._dibujar_etiqueta_3d(
                painter, cx, cy, escala, (x0 + x1) * 0.5, (y0 + y1) * 0.5,
                edif["altura"] + 0.55, edif["nombre"], forzar=True,
            )
        self._marco = MARCO_BAR
        self._dibujar_etiqueta_3d(
            painter, cx, cy, escala, 0.0, 0.0, 4.6, "Bar de Moe", forzar=True, destacada=True
        )
        self._marco = MARCO_MUNDO

        # 4. Etiqueta discreta superior y tooltip flotante sobre la maqueta
        self._dibujar_cabecera_lienzo(painter, luz_no_esencial, clima_on, temp_obj)
        if self._hover_id:
            self._dibujar_tooltip(painter, self._hover_id)

    def _dibujar_base_calle(self, painter, cx, cy, escala, activo):
        """Plinto hexagonal, suelo, aceras, carretera y línea discontinua central."""
        resaltar = activo == "maqueta_calle"
        plinto = self._hexagono_2d(RADIO_PLINTO, rot_deg=30.0)
        self._dibujar_prisma(
            painter, cx, cy, escala, plinto, -0.55, -0.10,
            "#16233D", color_borde="#2B416C"
        )
        suelo = self._hexagono_2d(RADIO_CALLE, rot_deg=30.0)
        self._dibujar_prisma(
            painter, cx, cy, escala, suelo, -0.10, 0.0,
            "#1D2C4A", color_borde="#365184",
            elem_id="maqueta_calle", resaltar=resaltar,
        )

        # Aceras y carretera: franjas a lo largo del eje Y recortadas por el hexágono.
        limite_acera = self._hexagono_2d(RADIO_CALLE - 0.35, rot_deg=30.0)
        limite_carretera = self._hexagono_2d(RADIO_CALLE - 0.15, rot_deg=30.0)
        for x0, x1 in (ACERA_IZQ, ACERA_DER):
            franja = self._recortar_poligono(self._rect_2d(x0, x1, -14.0, 14.0), limite_acera)
            self._dibujar_prisma(
                painter, cx, cy, escala, franja, 0.0, 0.07,
                "#3E5280", color_borde="#5A74A8",
                elem_id="maqueta_calle", resaltar=resaltar,
            )
        carretera = self._recortar_poligono(
            self._rect_2d(CARRETERA[0], CARRETERA[1], -14.0, 14.0), limite_carretera
        )
        self._dibujar_prisma(
            painter, cx, cy, escala, carretera, 0.0, 0.03,
            "#0B1325", color_borde="#24365B",
            elem_id="maqueta_calle", resaltar=resaltar,
        )

        # Línea central discontinua
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#E8EDF5")))
        y = -10.0
        while y < 10.0:
            poly = self._poligono(
                [(CARRETERA_EJE_X - 0.07, y, 0.035), (CARRETERA_EJE_X + 0.07, y, 0.035),
                 (CARRETERA_EJE_X + 0.07, y + 0.9, 0.035), (CARRETERA_EJE_X - 0.07, y + 0.9, 0.035)],
                cx, cy, escala,
            )
            painter.drawPolygon(poly)
            y += 1.8

    def _dibujar_bar_de_moe(self, painter, cx, cy, escala, activo, luz_no_esencial, clima_on, temp_obj):
        """Dibuja el Bar de Moe (planta cuadrada) en su parcela, con su terraza y su contenedor."""
        previo, self._marco = self._marco, MARCO_BAR
        try:
            h = SEMILADO_BAR
            # Suelo cuadrado del bar (antihorario) con rejilla de baldosas
            suelo = [(-h, -h), (h, -h), (h, h), (-h, h)]
            self._dibujar_prisma(
                painter, cx, cy, escala, suelo, 0.0, 0.06,
                "#243656", color_borde="#365184",
                elem_id="estructura_bar",
                resaltar=(activo == "estructura_bar"),
            )
            self._dibujar_baldosas(painter, cx, cy, escala)

            # Lista de objetos ordenados por profundidad para solapamiento 2.5D real
            objetos = []

            # Paredes del cuadrado (las traseras altas, las frontales rebajadas estilo maqueta)
            for idx in range(len(suelo)):
                x1, y1 = suelo[idx]
                x2, y2 = suelo[(idx + 1) % len(suelo)]
                mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
                rad = math.radians(self.angulo_camara)
                prof = mx * math.cos(rad) - my * math.sin(rad) + (mx * math.sin(rad) + my * math.cos(rad))
                es_trasera = prof < 0.15
                objetos.append((prof - 0.05, lambda i=idx, t=es_trasera: self._dibujar_segmento_pared(
                    painter, cx, cy, escala, suelo, i, t, activo
                )))

            # Terraza anexa (pared este, junto a la acera) y contenedor exterior S06
            objetos.append((self._profundidad(5.2, 0.0, 0.3),
                            lambda: self._dibujar_terraza(painter, cx, cy, escala, activo, luz_no_esencial)))
            objetos.append((self._profundidad(2.55, -4.75, 0.3),
                            lambda: self._dibujar_contenedor_s06(painter, cx, cy, escala, activo)))

            # Mobiliario y equipos interiores
            objetos.append((self._profundidad(-1.85, -1.65, 0.4),
                            lambda: self._dibujar_barra(painter, cx, cy, escala, activo, luz_no_esencial)))
            objetos.append((self._profundidad(-2.65, -2.55, 0.8),
                            lambda: self._dibujar_boton_sos(painter, cx, cy, escala, activo)))
            objetos.append((self._profundidad(-3.25, -0.65, 0.8),
                            lambda: self._dibujar_cuadro_consumo(painter, cx, cy, escala, activo)))
            objetos.append((self._profundidad(-0.20, -3.55, 0.9),
                            lambda: self._dibujar_maquinas(painter, cx, cy, escala, activo, luz_no_esencial)))
            objetos.append((self._profundidad(1.55, -2.90, 1.1),
                            lambda: self._dibujar_climatizacion(painter, cx, cy, escala, activo, clima_on, temp_obj)))
            objetos.append((self._profundidad(-0.45, 0.15, 0.3),
                            lambda: self._dibujar_mesas(painter, cx, cy, escala, activo, luz_no_esencial)))
            objetos.append((self._profundidad(-0.20, 3.65, 0.3),
                            lambda: self._dibujar_entrada_aforo(painter, cx, cy, escala, activo)))
            objetos.append((self._profundidad(0.10, -2.30, 1.5),
                            lambda: self._dibujar_sensores_aire(painter, cx, cy, escala, activo)))
            objetos.append((self._profundidad(-1.75, -1.25, 1.65),
                            lambda: self._dibujar_iluminacion(painter, cx, cy, escala, activo, luz_no_esencial)))

            objetos.sort(key=lambda item: item[0])
            for _, fn_dibujar in objetos:
                fn_dibujar()
        finally:
            self._marco = previo

    # ---- Edificios de relleno de la calle ----
    def _info_arista(self, p1, p2):
        """Longitud, tangente, normal exterior, visibilidad y sombreado de una arista."""
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        largo = math.hypot(dx, dy) or 1.0
        ux, uy = dx / largo, dy / largo
        nx, ny = uy, -ux
        rad = math.radians(self.angulo_camara)
        vx = nx * math.cos(rad) - ny * math.sin(rad)
        vy = nx * math.sin(rad) + ny * math.cos(rad)
        sombra = 0.68 + 0.16 * max(-1.0, min(1.0, vx - vy))
        return largo, (ux, uy), (nx, ny), (vx + vy) > -0.15, sombra

    def _dibujar_edificio_relleno(self, painter, cx, cy, escala, edif, activo):
        x0, x1, y0, y1 = edif["rect"]
        poly = self._recortar_poligono(
            self._rect_2d(x0, x1, y0, y1), self._hexagono_2d(RADIO_EDIFICIOS, rot_deg=30.0)
        )
        if len(poly) < 3:
            return
        alt = edif["altura"]
        color = edif["color"]
        elem_id = edif["id"]
        resaltar = activo == elem_id
        n = len(poly)
        centro = (sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n)

        # En los bares, la arista que mira a la carretera lleva puerta y toldo.
        puerta_idx = None
        if edif["estilo"] == "bar":
            objetivo = 1.0 if centro[0] < CARRETERA_EJE_X else -1.0
            mejor = 0.9
            for i in range(n):
                largo, _, nrm, _, _ = self._info_arista(poly[i], poly[(i + 1) % n])
                if largo > 1.6 and nrm[0] * objetivo > mejor:
                    mejor, puerta_idx = nrm[0] * objetivo, i

        toldo = None
        puerta_visible = False
        if puerta_idx is not None:
            p1, p2 = poly[puerta_idx], poly[(puerta_idx + 1) % n]
            largo, u, nrm, puerta_visible, _ = self._info_arista(p1, p2)
            mx, my = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5
            a = (mx - u[0] * 0.75, my - u[1] * 0.75)
            b = (mx + u[0] * 0.75, my + u[1] * 0.75)
            toldo = [a, (a[0] + nrm[0] * 0.5, a[1] + nrm[1] * 0.5),
                     (b[0] + nrm[0] * 0.5, b[1] + nrm[1] * 0.5), b]

        def dibujar_toldo():
            self._dibujar_prisma(
                painter, cx, cy, escala, toldo, 0.98, 1.08,
                edif["toldo"], color_borde="#131F38",
                elem_id=elem_id, resaltar=resaltar,
            )

        if toldo is not None and not puerta_visible:
            dibujar_toldo()  # queda detrás del edificio: se dibuja antes

        self._dibujar_prisma(
            painter, cx, cy, escala, poly, 0.0, alt,
            color, color_borde="#24365B",
            elem_id=elem_id, resaltar=resaltar,
        )
        # Cornisa del tejado
        cornisa = []
        for px, py in poly:
            d = math.hypot(px - centro[0], py - centro[1]) or 1.0
            cornisa.append((centro[0] + (px - centro[0]) * (1 + 0.14 / d),
                            centro[1] + (py - centro[1]) * (1 + 0.14 / d)))
        self._dibujar_prisma(
            painter, cx, cy, escala, cornisa, alt, alt + 0.10,
            QColor(color).lighter(125).name(), color_borde="#24365B",
            elem_id=elem_id, resaltar=resaltar,
        )
        if edif["estilo"] == "residencial":
            caseta = self._caja_2d(centro[0], centro[1], 0.9, 0.7)
            self._dibujar_prisma(
                painter, cx, cy, escala, caseta, alt + 0.10, alt + 0.45,
                "#5B6B91", color_borde="#24365B",
                elem_id=elem_id, resaltar=resaltar,
            )

        self._dibujar_ventanas(painter, cx, cy, escala, poly, alt, edif["estilo"], puerta_idx)

        if toldo is not None and puerta_visible:
            p1, p2 = poly[puerta_idx], poly[(puerta_idx + 1) % n]
            _, u, nrm, _, _ = self._info_arista(p1, p2)
            mx, my = (p1[0] + p2[0]) * 0.5 + nrm[0] * 0.01, (p1[1] + p2[1]) * 0.5 + nrm[1] * 0.01
            painter.setPen(QPen(QColor("#0E1830"), 0.8))
            painter.setBrush(QBrush(QColor("#101A30")))
            painter.drawPolygon(self._poligono(
                [(mx - u[0] * 0.4, my - u[1] * 0.4, 0.0), (mx + u[0] * 0.4, my + u[1] * 0.4, 0.0),
                 (mx + u[0] * 0.4, my + u[1] * 0.4, 0.95), (mx - u[0] * 0.4, my - u[1] * 0.4, 0.95)],
                cx, cy, escala,
            ))
            dibujar_toldo()

    def _dibujar_ventanas(self, painter, cx, cy, escala, poly, alt, estilo, puerta_idx):
        """Ventanas planas sobre las fachadas visibles (algunas encendidas, otras apagadas)."""
        n = len(poly)
        for i in range(n):
            p1, p2 = poly[i], poly[(i + 1) % n]
            largo, u, nrm, visible, _ = self._info_arista(p1, p2)
            if not visible or largo < 1.0:
                continue
            columnas = max(1, int((largo - 0.4) // 1.0))
            paso = largo / columnas
            if estilo == "bar":
                franjas = [(0.62, 1.15)]
            else:
                franjas = [(0.45 + 0.8 * r, 0.87 + 0.8 * r) for r in range(int((alt - 0.45) // 0.8))]
            for c in range(columnas):
                s0, s1 = paso * c + paso * 0.22, paso * (c + 1) - paso * 0.22
                if i == puerta_idx and abs((s0 + s1) * 0.5 - largo * 0.5) < 0.9:
                    continue
                for r, (za, zb) in enumerate(franjas):
                    encendida = (i * 5 + c * 3 + r * 7) % 4 != 0
                    painter.setPen(QPen(QColor("#0E1830"), 0.8))
                    painter.setBrush(QBrush(QColor("#F2D27A" if encendida else "#16213D")))
                    ax, ay = p1[0] + u[0] * s0 + nrm[0] * 0.012, p1[1] + u[1] * s0 + nrm[1] * 0.012
                    bx, by = p1[0] + u[0] * s1 + nrm[0] * 0.012, p1[1] + u[1] * s1 + nrm[1] * 0.012
                    painter.drawPolygon(self._poligono(
                        [(ax, ay, za), (bx, by, za), (bx, by, zb), (ax, ay, zb)], cx, cy, escala
                    ))

    def _dibujar_rejilla_fondo(self, painter, cx, cy, escala):
        painter.setPen(QPen(QColor(36, 54, 91, 90), 1.0))
        for g in range(-15, 16):
            p1 = self._proyectar(g, -15, -0.58, cx, cy, escala)
            p2 = self._proyectar(g, 15, -0.58, cx, cy, escala)
            painter.drawLine(p1, p2)
            p3 = self._proyectar(-15, g, -0.58, cx, cy, escala)
            p4 = self._proyectar(15, g, -0.58, cx, cy, escala)
            painter.drawLine(p3, p4)

    def _dibujar_baldosas(self, painter, cx, cy, escala):
        """Rejilla de baldosas sobre el suelo cuadrado del bar."""
        painter.setPen(QPen(QColor(78, 120, 185, 45), 1.0))
        h = SEMILADO_BAR
        for g in (-2.05, 0.0, 2.05):
            painter.drawLine(self._proyectar(g, -h, 0.06, cx, cy, escala),
                             self._proyectar(g, h, 0.06, cx, cy, escala))
            painter.drawLine(self._proyectar(-h, g, 0.06, cx, cy, escala),
                             self._proyectar(h, g, 0.06, cx, cy, escala))

    def _dibujar_segmento_pared(self, painter, cx, cy, escala, suelo_hex, idx, es_trasera, activo):
        x1, y1 = suelo_hex[idx]
        x2, y2 = suelo_hex[(idx + 1) % len(suelo_hex)]
        dx, dy = x2 - x1, y2 - y1
        largo = math.hypot(dx, dy) or 1.0
        # Vector hacia el interior para dar grosor a la pared
        nx, ny = dy / largo * 0.16, -dx / largo * 0.16
        base = [(x1, y1), (x2, y2), (x2 + nx, y2 + ny), (x1 + nx, y1 + ny)]
        altura = 1.65 if es_trasera else 0.26
        color = "#283D66" if es_trasera else "#223559"
        self._dibujar_prisma(
            painter, cx, cy, escala, base, 0.0, altura,
            color,
            color_borde="#42619C",
            elem_id="estructura_bar",
            resaltar=(activo == "estructura_bar"),
        )

    def _dibujar_barra(self, painter, cx, cy, escala, activo, luz_no_esencial):
        resaltar = activo == "barra_alcohol"
        # Mostrador principal en L
        mostrador_1 = self._caja_2d(-2.0, -1.5, 2.2, 0.65)
        self._dibujar_prisma(
            painter, cx, cy, escala, mostrador_1, 0.0, 0.72,
            "#8A5A2B", color_borde="#523214",
            elem_id="barra_alcohol", resaltar=resaltar,
        )
        mostrador_2 = self._caja_2d(-0.95, -1.95, 0.65, 1.35)
        self._dibujar_prisma(
            painter, cx, cy, escala, mostrador_2, 0.0, 0.72,
            "#9A6633", color_borde="#523214",
            elem_id="barra_alcohol", resaltar=resaltar,
        )
        # Tirador de cerveza / dispensador S08
        grifo = self._caja_2d(-1.75, -1.5, 0.24, 0.24)
        self._dibujar_prisma(
            painter, cx, cy, escala, grifo, 0.72, 1.08,
            "#dca135", color_borde="#8F6518",
            elem_id="barra_alcohol", resaltar=resaltar,
        )
        # Neón de barra (depende de iluminación no esencial)
        color_neon = "#F5B841" if luz_no_esencial else "#384359"
        neon = self._caja_2d(-2.0, -1.16, 2.0, 0.07)
        self._dibujar_prisma(
            painter, cx, cy, escala, neon, 0.62, 0.69,
            color_neon, color_borde="#24365B",
            elem_id="iluminacion_no_esencial",
            resaltar=(activo == "iluminacion_no_esencial"),
        )
        # 3 taburetes delante de la barra
        for tx, ty in ((-2.45, -0.75), (-1.85, -0.75), (-1.25, -0.75)):
            tab = self._caja_2d(tx, ty, 0.32, 0.32)
            self._dibujar_prisma(
                painter, cx, cy, escala, tab, 0.0, 0.44,
                "#4e78b9", color_borde="#24365B",
                elem_id="barra_alcohol", resaltar=resaltar,
            )
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, -1.75, -1.5, 1.32, "S08 Barra")

    def _dibujar_mesas(self, painter, cx, cy, escala, activo, luz_no_esencial):
        resaltar = activo == "zona_mesas"
        mesas = [(0.55, 0.15), (-0.75, 1.35), (1.35, 1.55)]
        for mx, my in mesas:
            if luz_no_esencial:
                # Halo cálido bajo cada mesa cuando las luces no esenciales están encendidas
                centro = self._proyectar(mx, my, 0.02, cx, cy, escala)
                grad = QRadialGradient(centro, escala * 0.95)
                grad.setColorAt(0.0, QColor(220, 161, 53, 70))
                grad.setColorAt(1.0, QColor(220, 161, 53, 0))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(grad)
                painter.drawEllipse(centro, escala * 0.95, escala * 0.60)

            # Sillas
            for sx, sy in ((mx - 0.52, my), (mx + 0.52, my)):
                silla = self._caja_2d(sx, sy, 0.28, 0.28)
                self._dibujar_prisma(
                    painter, cx, cy, escala, silla, 0.0, 0.34,
                    "#355387", color_borde="#1B2B4A",
                    elem_id="zona_mesas", resaltar=resaltar,
                )
            # Mesa hexagonal pequeña
            tablero = [(mx + 0.42 * math.cos(math.radians(k * 60)),
                        my + 0.42 * math.sin(math.radians(k * 60))) for k in range(6)]
            self._dibujar_prisma(
                painter, cx, cy, escala, tablero, 0.34, 0.46,
                "#B6844E", color_borde="#5E3E1E",
                elem_id="zona_mesas", resaltar=resaltar,
            )

        # Personas simuladas en función del aforo
        num_personas = min(14, max(0, round(self.aforo_actual / 4.5)))
        posiciones = [
            (0.55, -0.30), (0.55, 0.60), (-0.75, 0.90), (-0.75, 1.80),
            (1.35, 1.10), (1.35, 2.00), (-2.45, -0.75), (-1.85, -0.75),
            (-1.25, -0.75), (0.10, 0.80), (0.95, 0.85), (-0.15, 2.10),
            (0.45, 2.55), (-1.35, 0.25),
        ]
        color_p = "#E5574F" if self.aforo_actual > self.aforo_maximo else "#3FB68B"
        for px, py in posiciones[:num_personas]:
            p = self._caja_2d(px, py, 0.22, 0.22)
            self._dibujar_prisma(
                painter, cx, cy, escala, p, 0.36, 0.82,
                color_p, color_borde="#102230",
                elem_id="zona_mesas", resaltar=resaltar,
            )

        # Sensor S04 Ruido en el centro de las mesas
        s04 = self._caja_2d(0.35, 0.85, 0.24, 0.24)
        self._dibujar_prisma(
            painter, cx, cy, escala, s04, 0.0, 0.14,
            "#4e78b9", color_borde="#dca135",
            elem_id="zona_mesas", resaltar=resaltar,
        )
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, 0.45, 0.85, 0.95, "S04 Ruido")

    def _dibujar_maquinas(self, painter, cx, cy, escala, activo, luz_no_esencial):
        resaltar = activo == "maquinas_recreativas"
        # Máquina de tabaco
        m1 = self._caja_2d(-0.65, -3.45, 0.62, 0.48)
        self._dibujar_prisma(
            painter, cx, cy, escala, m1, 0.0, 1.25,
            "#4e78b9", color_borde="#1E3054",
            elem_id="maquinas_recreativas", resaltar=resaltar,
        )
        # Tragaperras
        m2 = self._caja_2d(0.15, -3.45, 0.62, 0.48)
        self._dibujar_prisma(
            painter, cx, cy, escala, m2, 0.0, 1.18,
            "#dca135" if luz_no_esencial else "#7E6433",
            color_borde="#4F3D19",
            elem_id="maquinas_recreativas", resaltar=resaltar,
        )
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, -0.25, -3.45, 1.48, "S09 Máquinas")

    def _dibujar_climatizacion(self, painter, cx, cy, escala, activo, clima_on, temp_obj):
        resaltar = activo == "climatizacion_dht"
        color_unidad = "#3FB68B" if clima_on else "#64728C"
        unidad = self._caja_2d(1.65, -2.75, 1.05, 0.36)
        self._dibujar_prisma(
            painter, cx, cy, escala, unidad, 1.05, 1.42,
            color_unidad, color_borde="#1C3B34",
            elem_id="climatizacion_dht", resaltar=resaltar,
        )
        # Sensor DHT22 S10 junto al split
        dht = self._caja_2d(2.35, -2.55, 0.22, 0.22)
        self._dibujar_prisma(
            painter, cx, cy, escala, dht, 0.90, 1.12,
            "#4e78b9", color_borde="#E8EDF5",
            elem_id="climatizacion_dht", resaltar=resaltar,
        )
        # Ondas animadas de aire si la climatización está encendida
        if clima_on:
            despl = 0.25 * (0.5 + 0.5 * math.sin(self._fase_anim))
            painter.setPen(QPen(QColor(63, 182, 139, 175), 1.8, Qt.PenStyle.DashLine))
            for ox in (-0.30, 0.0, 0.30):
                p1 = self._proyectar(1.65 + ox, -2.52, 1.05, cx, cy, escala)
                p2 = self._proyectar(1.65 + ox, -1.85 - despl, 0.72, cx, cy, escala)
                painter.drawLine(p1, p2)

        estado_c = f"{temp_obj:.0f}°C" if clima_on else "OFF"
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, 1.75, -2.75, 1.65, f"S10 Clima {estado_c}")

    def _dibujar_sensores_aire(self, painter, cx, cy, escala, activo):
        resaltar = activo == "sensores_aire"
        for sx, sy in ((-0.15, -2.10), (0.35, -2.10)):
            nodo = self._caja_2d(sx, sy, 0.26, 0.26)
            self._dibujar_prisma(
                painter, cx, cy, escala, nodo, 1.38, 1.56,
                "#E5574F" if sx < 0 else "#dca135",
                color_borde="#131F38",
                elem_id="sensores_aire", resaltar=resaltar,
            )
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, 0.10, -2.10, 1.75, "S02/S03 Aire")

    def _dibujar_cuadro_consumo(self, painter, cx, cy, escala, activo):
        resaltar = activo == "cuadro_consumo"
        caja = self._caja_2d(-3.25, -0.55, 0.30, 0.48)
        self._dibujar_prisma(
            painter, cx, cy, escala, caja, 0.55, 1.15,
            "#4e78b9", color_borde="#dca135",
            elem_id="cuadro_consumo", resaltar=resaltar,
        )
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, -3.25, -0.55, 1.38, "S07 kW")

    def _dibujar_boton_sos(self, painter, cx, cy, escala, activo):
        resaltar = activo == "boton_sos"
        base = self._caja_2d(-2.75, -2.25, 0.28, 0.28)
        self._dibujar_prisma(
            painter, cx, cy, escala, base, 0.72, 0.90,
            "#E5574F", color_borde="#FFFFFF",
            elem_id="boton_sos", resaltar=resaltar,
        )
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, -2.75, -2.25, 1.15, "S11 SOS")

    def _dibujar_iluminacion(self, painter, cx, cy, escala, activo, luz_no_esencial):
        # Foco esencial (sobre barra, siempre encendido)
        foco_es = self._caja_2d(-1.80, -1.35, 0.34, 0.34)
        self._dibujar_prisma(
            painter, cx, cy, escala, foco_es, 1.58, 1.74,
            "#FFF1B8", color_borde="#dca135",
            elem_id="iluminacion_esencial",
            resaltar=(activo == "iluminacion_esencial"),
        )
        p_es = self._proyectar(-1.80, -1.35, 1.66, cx, cy, escala)
        grad_es = QRadialGradient(p_es, escala * 1.1)
        grad_es.setColorAt(0.0, QColor(255, 241, 184, 130))
        grad_es.setColorAt(1.0, QColor(255, 241, 184, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad_es)
        painter.drawEllipse(p_es, escala * 1.1, escala * 0.75)
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, -1.80, -1.35, 1.95, "Luz Esencial")

        # Foco no esencial (sobre zona mesas)
        foco_no = self._caja_2d(0.45, 0.90, 0.38, 0.38)
        self._dibujar_prisma(
            painter, cx, cy, escala, foco_no, 1.58, 1.74,
            "#dca135" if luz_no_esencial else "#384359",
            color_borde="#24365B",
            elem_id="iluminacion_no_esencial",
            resaltar=(activo == "iluminacion_no_esencial"),
        )
        if luz_no_esencial:
            p_no = self._proyectar(0.45, 0.90, 1.66, cx, cy, escala)
            grad_no = QRadialGradient(p_no, escala * 1.2)
            grad_no.setColorAt(0.0, QColor(220, 161, 53, 120))
            grad_no.setColorAt(1.0, QColor(220, 161, 53, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(grad_no)
            painter.drawEllipse(p_no, escala * 1.2, escala * 0.8)
        self._dibujar_etiqueta_3d(
            painter, cx, cy, escala, 0.45, 0.90, 1.95,
            "Luz No Esencial ON" if luz_no_esencial else "Luz No Esencial OFF",
        )

    def _dibujar_entrada_aforo(self, painter, cx, cy, escala, activo):
        resaltar = activo == "entrada_aforo"
        # Alfombra de acceso y 2 postes IR
        alfombra = self._caja_2d(0.0, 3.65, 1.35, 0.75)
        self._dibujar_prisma(
            painter, cx, cy, escala, alfombra, 0.0, 0.04,
            "#4e78b9", color_borde="#dca135",
            elem_id="entrada_aforo", resaltar=resaltar,
        )
        for px in (-0.58, 0.58):
            poste = self._caja_2d(px, 3.65, 0.16, 0.16)
            self._dibujar_prisma(
                painter, cx, cy, escala, poste, 0.04, 0.75,
                "#3FB68B" if self.aforo_actual <= self.aforo_maximo else "#E5574F",
                color_borde="#131F38",
                elem_id="entrada_aforo", resaltar=resaltar,
            )
        # Haz infrarrojo entre los 2 sensores S01
        p1 = self._proyectar(-0.50, 3.65, 0.55, cx, cy, escala)
        p2 = self._proyectar(0.50, 3.65, 0.55, cx, cy, escala)
        painter.setPen(QPen(QColor("#E5574F"), 1.6, Qt.PenStyle.DashLine))
        painter.drawLine(p1, p2)
        self._dibujar_etiqueta_3d(
            painter, cx, cy, escala, 0.0, 3.65, 1.02,
            f"S01 ({self.aforo_actual}/{self.aforo_maximo})",
        )

    def _dibujar_terraza(self, painter, cx, cy, escala, activo, luz_no_esencial):
        resaltar = activo == "terraza_exterior"
        # Plataforma exterior adosada al ras de la pared este (x = 4.10..6.30, y = -1.60..1.60)
        tarima = self._caja_2d(5.20, 0.0, 2.20, 3.10)
        color_tarima = "#6E4F33" if self.terraza_abierta else "#2D394F"
        self._dibujar_prisma(
            painter, cx, cy, escala, tarima, -0.10, 0.03,
            color_tarima, color_borde="#3E5685",
            elem_id="terraza_exterior", resaltar=resaltar,
        )
        # Barandilla perimetral de terraza
        for bx, by, bw, bh in (
            (6.25, 0.0, 0.10, 3.05),
            (5.20, -1.50, 2.15, 0.10),
            (5.20, 1.50, 2.15, 0.10),
        ):
            bar = self._caja_2d(bx, by, bw, bh)
            self._dibujar_prisma(
                painter, cx, cy, escala, bar, 0.03, 0.34,
                "#4e78b9" if self.terraza_abierta else "#3A4763",
                color_borde="#1C2D4F",
                elem_id="terraza_exterior", resaltar=resaltar,
            )
        # Mesas de terraza + sombrilla si está abierta
        for ty in (-0.75, 0.75):
            mesa = self._caja_2d(5.22, ty, 0.58, 0.58)
            self._dibujar_prisma(
                painter, cx, cy, escala, mesa, 0.03, 0.40,
                "#B6844E" if self.terraza_abierta else "#4F5A70",
                color_borde="#24365B",
                elem_id="terraza_exterior", resaltar=resaltar,
            )
        if self.terraza_abierta:
            mastil = self._caja_2d(5.22, 0.0, 0.10, 0.10)
            self._dibujar_prisma(
                painter, cx, cy, escala, mastil, 0.03, 1.12,
                "#CBD5E1", color_borde="#24365B",
                elem_id="terraza_exterior", resaltar=resaltar,
            )
            sombrilla = self._caja_2d(5.22, 0.0, 1.32, 1.32)
            self._dibujar_prisma(
                painter, cx, cy, escala, sombrilla, 1.12, 1.22,
                "#dca135" if luz_no_esencial else "#8F6A29",
                color_borde="#523910",
                elem_id="terraza_exterior", resaltar=resaltar,
            )
        estado_t = "Abierta" if self.terraza_abierta else "Cerrada"
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, 5.22, 0.0, 1.48, f"S05 Terraza ({estado_t})")

    def _dibujar_contenedor_s06(self, painter, cx, cy, escala, activo):
        resaltar = activo == "contenedor_residuos"
        cont = self._caja_2d(2.55, -4.75, 0.74, 0.70)
        self._dibujar_prisma(
            painter, cx, cy, escala, cont, -0.10, 0.62,
            "#3FB68B", color_borde="#1C4E3C",
            elem_id="contenedor_residuos", resaltar=resaltar,
        )
        tapa = self._caja_2d(2.55, -4.75, 0.80, 0.76)
        self._dibujar_prisma(
            painter, cx, cy, escala, tapa, 0.62, 0.72,
            "#2D8C6A", color_borde="#1C4E3C",
            elem_id="contenedor_residuos", resaltar=resaltar,
        )
        self._dibujar_etiqueta_3d(painter, cx, cy, escala, 2.55, -4.75, 0.96, "S06 Contenedor")

    def _dibujar_etiqueta_3d(self, painter, cx, cy, escala, x, y, z, texto, forzar=False, destacada=False):
        if not self.mostrar_etiquetas and not forzar:
            return
        p = self._proyectar(x, y, z, cx, cy, escala)
        font = QFont("Segoe UI", 8, QFont.Weight.DemiBold)
        painter.setFont(font)
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(texto) + 12
        th = fm.height() + 4
        rect = QRectF(p.x() - tw * 0.5, p.y() - th * 0.5, tw, th)
        painter.setPen(QPen(QColor("#dca135" if destacada else "#24365B"), 1.6 if destacada else 1.0))
        painter.setBrush(QBrush(QColor(11, 20, 38, 210)))
        painter.drawRoundedRect(rect, 5.0, 5.0)
        painter.setPen(QColor("#dca135" if destacada else "#E8EDF5"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, texto)

    def _dibujar_cabecera_lienzo(self, painter, luz_no_esencial, clima_on, temp_obj):
        painter.setFont(QFont("Segoe UI", 9))
        estado_luz = "Encendida" if luz_no_esencial else "Apagada"
        estado_clima = f"{temp_obj:.1f} °C" if clima_on else "Apagada"
        info = (
            f"Calle 2.5D Isométrica  ·  Arrastra para rotar ({self.angulo_camara:.0f}°)  ·  Rueda: zoom  ·  "
            f"Luz no esencial: {estado_luz}  ·  Clima: {estado_clima}"
        )
        painter.setPen(QColor("#8D9BB8"))
        painter.drawText(16, 24, info)

    def _dibujar_tooltip(self, painter, elem_id):
        meta = ELEMENTOS_MAQUETA.get(elem_id)
        if not meta:
            return

        titulo = meta["nombre"]
        subtitulo = meta["tipo"]
        resumen = meta["resumen"]
        estado = self.estado_texto_elemento(elem_id)

        ancho = 310
        alto = 132
        x = self._pos_raton.x() + 18
        y = self._pos_raton.y() + 18
        if x + ancho > self.width() - 12:
            x = max(12, self._pos_raton.x() - ancho - 16)
        if y + alto > self.height() - 12:
            y = max(12, self._pos_raton.y() - alto - 16)

        rect = QRectF(x, y, ancho, alto)
        path = QPainterPath()
        path.addRoundedRect(rect, 10.0, 10.0)
        painter.setPen(QPen(QColor("#dca135"), 1.4))
        painter.setBrush(QBrush(QColor(19, 31, 56, 242)))
        painter.drawPath(path)

        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.setPen(QColor("#dca135"))
        painter.drawText(QRectF(x + 12, y + 8, ancho - 24, 22), Qt.AlignmentFlag.AlignLeft, titulo)

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
        painter.setPen(QColor("#4e78b9"))
        painter.drawText(QRectF(x + 12, y + 29, ancho - 24, 18), Qt.AlignmentFlag.AlignLeft, subtitulo)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#E8EDF5"))
        painter.drawText(
            QRectF(x + 12, y + 48, ancho - 24, 56),
            Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap,
            resumen,
        )

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#3FB68B"))
        painter.drawText(QRectF(x + 12, y + 106, ancho - 24, 20), Qt.AlignmentFlag.AlignLeft, estado)

    # ---- Eventos de ratón (hover, clic para fijar, arrastre para rotar) ----
    def _detectar_elemento(self, punto):
        for elem_id, poly in reversed(self._hitboxes):
            if poly.containsPoint(punto, Qt.FillRule.OddEvenFill):
                return elem_id
        return None

    def _notificar_seleccion(self):
        if callable(self.on_seleccion_cambiada):
            self.on_seleccion_cambiada(self.elemento_activo())

    def mouseMoveEvent(self, event):
        pos = event.position()
        self._pos_raton = pos
        if self._arrastrando:
            delta = pos.x() - self._ultimo_x
            self._ultimo_x = pos.x()
            self.set_angulo_camara(self.angulo_camara + delta * 0.45)
            return

        nuevo_hover = self._detectar_elemento(pos)
        if nuevo_hover != self._hover_id:
            self._hover_id = nuevo_hover
            self.setCursor(
                Qt.CursorShape.PointingHandCursor
                if nuevo_hover
                else Qt.CursorShape.ArrowCursor
            )
            self._notificar_seleccion()
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            self._arrastrando = True
            self._ultimo_x = pos.x()
            clic_elem = self._detectar_elemento(pos)
            self._fijado_id = clic_elem
            self._notificar_seleccion()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._arrastrando = False

    def wheelEvent(self, event):
        paso = event.angleDelta().y()
        if paso:
            self.set_zoom(self.zoom * (1.12 if paso > 0 else 1.0 / 1.12))
            if callable(self.on_zoom_cambiado):
                self.on_zoom_cambiado(self.zoom)
        event.accept()

    def leaveEvent(self, event):
        self._hover_id = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self._notificar_seleccion()
        self.update()


class VentanaMaquetaBar(QWidget):
    """Ventana completa con el plano 2.5D isométrico y controles interactivos."""

    def __init__(self, control_energetico=None, sistema=None):
        super().__init__()
        self.sistema = sistema
        ctrl = sistema.control_energetico if sistema is not None else control_energetico
        self.setWindowTitle("El Bar de Moe · Calle en Maqueta Hexagonal 2.5D Interactiva")
        self.resize(1240, 720)

        layout_raiz = QHBoxLayout(self)
        layout_raiz.setContentsMargins(16, 16, 16, 16)
        layout_raiz.setSpacing(14)

        # Lienzo 2.5D principal
        self.maqueta = MaquetaBarWidget(control_energetico=ctrl)
        self.maqueta.on_seleccion_cambiada = self._actualizar_ficha
        self.maqueta.on_angulo_cambiado = self._sincronizar_rotacion
        layout_raiz.addWidget(self.maqueta, stretch=1)

        # Panel lateral de inspección y simulación
        panel = QFrame()
        panel.setObjectName("panelAviso")
        panel.setFixedWidth(320)
        v_panel = QVBoxLayout(panel)
        v_panel.setContentsMargins(16, 16, 16, 16)
        v_panel.setSpacing(10)

        lbl_titulo = QLabel("Maqueta de la Calle 2.5D")
        lbl_titulo.setObjectName("lblAvisoTitulo")
        v_panel.addWidget(lbl_titulo)

        lbl_sub = QLabel(
            "Calle hexagonal con el Bar de Moe y sus vecinos. Pasa el ratón por "
            "cualquier elemento para ver qué es y qué hace. Arrastra para rotar "
            "y usa la rueda para acercar."
        )
        lbl_sub.setObjectName("lblUltimoAviso")
        lbl_sub.setWordWrap(True)
        v_panel.addWidget(lbl_sub)

        # Control de aviso energético del Ayuntamiento
        lbl_aviso = QLabel("Simular aviso del Ayuntamiento:")
        lbl_aviso.setObjectName("lblNivelEtiqueta")
        v_panel.addWidget(lbl_aviso)

        self.cmbAviso = QComboBox()
        self.cmbAviso.addItem("Normal (22 °C, todo encendido)", "normal")
        self.cmbAviso.addItem("Moderado (23.5 °C, sin luz no esencial)", "moderado")
        self.cmbAviso.addItem("Alto (24 °C, sin luz no esencial)", "alto")
        self.cmbAviso.addItem("Crítico (Clima OFF, solo luz esencial)", "critico")
        self.cmbAviso.currentIndexChanged.connect(self._cambiar_aviso)
        v_panel.addWidget(self.cmbAviso)

        # Toggle terraza S05
        self.btnTerraza = QPushButton("Terraza (S05): Abierta")
        self.btnTerraza.clicked.connect(self._alternar_terraza)
        v_panel.addWidget(self.btnTerraza)

        # Slider de aforo S01
        self.lblAforo = QLabel("Aforo simulado (S01): 28 / 60")
        self.lblAforo.setObjectName("lblNivelEtiqueta")
        v_panel.addWidget(self.lblAforo)

        self.sldAforo = QSlider(Qt.Orientation.Horizontal)
        self.sldAforo.setRange(0, 65)
        self.sldAforo.setValue(28)
        self.sldAforo.valueChanged.connect(self._cambiar_aforo)
        v_panel.addWidget(self.sldAforo)

        # Slider de rotación
        self.lblRotacion = QLabel("Ángulo de vista: 24°")
        self.lblRotacion.setObjectName("lblNivelEtiqueta")
        v_panel.addWidget(self.lblRotacion)

        self.sldRotacion = QSlider(Qt.Orientation.Horizontal)
        self.sldRotacion.setRange(0, 359)
        self.sldRotacion.setValue(24)
        self.sldRotacion.valueChanged.connect(self._cambiar_rotacion)
        v_panel.addWidget(self.sldRotacion)

        self.btnFoco = QPushButton("Enfocar el Bar de Moe")
        self.btnFoco.clicked.connect(self._alternar_foco)
        v_panel.addWidget(self.btnFoco)

        btn_reset = QPushButton("Restablecer vista")
        btn_reset.clicked.connect(self._restablecer_vista)
        v_panel.addWidget(btn_reset)

        self.chkEtiquetas = QCheckBox("Mostrar etiquetas (S01-S11)")
        self.chkEtiquetas.setChecked(True)
        self.chkEtiquetas.toggled.connect(self.maqueta.set_mostrar_etiquetas)
        v_panel.addWidget(self.chkEtiquetas)

        # Ficha fija del elemento inspeccionado
        ficha = QFrame()
        ficha.setObjectName("cardAforo")
        v_ficha = QVBoxLayout(ficha)
        v_ficha.setContentsMargins(12, 12, 12, 12)
        v_ficha.setSpacing(6)

        self.lblFichaTitulo = QLabel("Elemento seleccionado")
        self.lblFichaTitulo.setObjectName("lblAforoTitulo")
        self.lblFichaTitulo.setWordWrap(True)
        v_ficha.addWidget(self.lblFichaTitulo)

        self.lblFichaTipo = QLabel("Pasa el cursor sobre la maqueta")
        self.lblFichaTipo.setObjectName("lblCo2Umbral")
        self.lblFichaTipo.setWordWrap(True)
        v_ficha.addWidget(self.lblFichaTipo)

        self.lblFichaResumen = QLabel(
            "El Bar de Moe incluye los 11 sensores (S01-S11), circuitos de iluminación "
            "esencial/no esencial, climatización y terraza exterior."
        )
        self.lblFichaResumen.setWordWrap(True)
        v_ficha.addWidget(self.lblFichaResumen)

        self.lblFichaEstado = QLabel("Estado: Listo")
        self.lblFichaEstado.setStyleSheet("color: #3FB68B; font-weight: 600;")
        self.lblFichaEstado.setWordWrap(True)
        v_ficha.addWidget(self.lblFichaEstado)

        v_panel.addWidget(ficha, stretch=1)
        layout_raiz.addWidget(panel)

        if self.sistema is not None:
            self._sync_timer = QTimer(self)
            self._sync_timer.timeout.connect(self.sincronizar_con_sistema)
            self._sync_timer.start(1500)
            self.sincronizar_con_sistema()

    def sincronizar_con_sistema(self):
        """Refleja en la maqueta 2.5D los valores en vivo de SistemaBar."""
        if self.sistema is None:
            return
        lectura_s01 = self.sistema.ultimas_lecturas.get("S01")
        if lectura_s01 is not None:
            aforo = int(lectura_s01["valor"])
            self.maqueta.set_aforo(aforo)
            self.sldAforo.blockSignals(True)
            self.sldAforo.setValue(min(aforo, self.sldAforo.maximum()))
            self.sldAforo.blockSignals(False)
            self.lblAforo.setText(f"Aforo simulado (S01): {aforo} / {self.maqueta.aforo_maximo}")

        abierta = self.sistema.terraza_abierta
        self.maqueta.set_terraza_abierta(abierta)
        self.btnTerraza.setText(f"Terraza (S05): {'Abierta' if abierta else 'Cerrada'}")

        ultimo = (
            self.sistema.ayuntamiento.obtener_ultimo_aviso()
            if self.sistema.ayuntamiento.ruta_avisos.exists()
            else None
        )
        if ultimo is not None:
            self.maqueta.nivel_aviso = ultimo.nivel_restriccion
            idx = self.cmbAviso.findData(ultimo.nivel_restriccion)
            if idx >= 0:
                self.cmbAviso.blockSignals(True)
                self.cmbAviso.setCurrentIndex(idx)
                self.cmbAviso.blockSignals(False)

    def _cambiar_aviso(self):
        nivel = self.cmbAviso.currentData()
        self.maqueta.aplicar_nivel_aviso(nivel)

    def _alternar_terraza(self):
        nuevo = not self.maqueta.terraza_abierta
        self.maqueta.set_terraza_abierta(nuevo)
        self.btnTerraza.setText(
            f"Terraza (S05): {'Abierta' if nuevo else 'Cerrada'}"
        )

    def _cambiar_aforo(self, valor):
        self.maqueta.set_aforo(valor)
        self.lblAforo.setText(f"Aforo simulado (S01): {valor} / {self.maqueta.aforo_maximo}")

    def _cambiar_rotacion(self, grados):
        self.maqueta.set_angulo_camara(grados)
        self.lblRotacion.setText(f"Ángulo de vista: {grados}°")

    def _sincronizar_rotacion(self, grados):
        valor = int(round(grados)) % 360
        self.sldRotacion.blockSignals(True)
        self.sldRotacion.setValue(valor)
        self.sldRotacion.blockSignals(False)
        self.lblRotacion.setText(f"Ángulo de vista: {valor}°")

    def _alternar_foco(self):
        enfocar = not self.maqueta.enfocar_bar
        self.maqueta.set_enfocar_bar(enfocar)
        self.btnFoco.setText("Ver la calle completa" if enfocar else "Enfocar el Bar de Moe")

    def _restablecer_vista(self):
        self.maqueta.restablecer_vista()
        self.btnFoco.setText("Enfocar el Bar de Moe")

    def _actualizar_ficha(self, elem_id):
        if not elem_id or elem_id not in ELEMENTOS_MAQUETA:
            self.lblFichaTitulo.setText("Elemento seleccionado")
            self.lblFichaTipo.setText("Pasa el cursor sobre la maqueta")
            self.lblFichaResumen.setText(
                "El Bar de Moe incluye los 11 sensores (S01-S11), circuitos de iluminación "
                "esencial/no esencial, climatización y terraza exterior."
            )
            self.lblFichaEstado.setText("Estado: Listo")
            return

        meta = ELEMENTOS_MAQUETA[elem_id]
        self.lblFichaTitulo.setText(meta["nombre"])
        self.lblFichaTipo.setText(meta["tipo"])
        self.lblFichaResumen.setText(meta["resumen"])
        self.lblFichaEstado.setText(self.maqueta.estado_texto_elemento(elem_id))


def main():
    """Lanza la ventana de la maqueta 2.5D de forma independiente."""
    app = QApplication(sys.argv)
    if QSS_PATH.exists():
        app.setStyleSheet(QSS_PATH.read_text(encoding="utf-8"))
    ventana = VentanaMaquetaBar()
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
