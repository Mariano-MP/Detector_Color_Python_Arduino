# ================== LIBRERÍAS ==================
import cv2                     # OpenCV: captura de video y procesamiento de imagen
import numpy as np             # Operaciones numéricas y de matrices
import serial                  # Comunicación serial (Arduino)
import serial.tools.list_ports # Para listar puertos disponibles
import time                    # Delays
import sys                     # Salir del programa
import tkinter as tk           # Interfaz gráfica
from tkinter import ttk, messagebox
from PIL import Image, ImageTk # Convertir frames de OpenCV a Tkinter

# ================== FUNCIONES DE PUERTOS ==================
def listar_puertos():
    """Lista los puertos seriales disponibles en consola"""
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print("🔌 No se detectaron puertos serie.")
    else:
        print("🔌 Puertos serie detectados:")
        for p in ports:
            print("   ", p.device, "-", p.description)

# ================== CONFIGURACIÓN SERIAL ==================
SERIAL_PORT = "COM3"   # Ajustar según el puerto de tu Arduino
BAUDRATE = 9600
arduino = None
serial_enabled = False

listar_puertos()
try:
    arduino = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=1)
    serial_enabled = True
    print(f"✅ Puerto serie abierto en {SERIAL_PORT} a {BAUDRATE} baudios")
    time.sleep(2)  # Espera para estabilizar conexión
except Exception as e:
    print(f"⚠ No se pudo abrir {SERIAL_PORT}: {e}")
    print("   -> Modo simulación (no se enviarán datos por serie)")

# ================== PARÁMETROS ==================
TAMANO_CUADRO = 10       # Tamaño de cuadro para tomar muestra de color
MAX_COLORES = 3          # Máximo de colores a seleccionar
MIN_PIXELES = 500        # Umbral mínimo de detección (para evitar ruido)

colores_seleccionados = []   # HSV promedio de cada color elegido
rangos_hsv = []              # Rangos [lower, upper] por color
frame_actual = None
marcadores = [0] * MAX_COLORES        # Contadores por color
detected_prev = [False] * MAX_COLORES # Estado previo para debounce

# ================== FUNCIÓN: SELECCIÓN DE COLOR ==================
def seleccionar_color_por_coords(cx, cy):
    """Selecciona un color del frame en las coordenadas dadas (click en pantalla)."""
    global frame_actual, colores_seleccionados, rangos_hsv

    if frame_actual is None:
        print("⚠ No hay frame disponible para seleccionar.")
        return
    if len(colores_seleccionados) >= MAX_COLORES:
        print("⚠ Ya se seleccionaron los 3 colores.")
        return

    # Define área alrededor del punto clickeado
    h, w = frame_actual.shape[:2]
    x1 = max(cx - TAMANO_CUADRO//2, 0)
    y1 = max(cy - TAMANO_CUADRO//2, 0)
    x2 = min(cx + TAMANO_CUADRO//2 + 1, w)
    y2 = min(cy + TAMANO_CUADRO//2 + 1, h)
    area = frame_actual[y1:y2, x1:x2]

    if area.size == 0:
        print("⚠ Área de muestreo vacía")
        return

    # Promedio y desviación estándar en HSV
    hsv_area = cv2.cvtColor(area, cv2.COLOR_BGR2HSV)
    h_mean, s_mean, v_mean = [int(np.mean(hsv_area[:,:,i])) for i in range(3)]
    h_std, s_std, v_std = [int(np.std(hsv_area[:,:,i])) for i in range(3)]
    color_hsv = (h_mean, s_mean, v_mean)
    colores_seleccionados.append(color_hsv)

    # Calcula rango de tolerancia
    margen = 25
    lower = np.array([max(h_mean - h_std - margen, 0),
                      max(s_mean - s_std - margen, 0),
                      max(v_mean - v_std - margen, 0)], dtype=np.uint8)
    upper = np.array([min(h_mean + h_std + margen, 179),
                      min(s_mean + s_std + margen, 255),
                      min(v_mean + v_std + margen, 255)], dtype=np.uint8)
    rangos_hsv.append((lower, upper))

    # Convierte HSV a color visual (hex) para mostrar en GUI
    hsv_pixel = np.uint8([[[h_mean, s_mean, v_mean]]])
    bgr_pixel = cv2.cvtColor(hsv_pixel, cv2.COLOR_HSV2BGR)[0][0]
    r, g, b = int(bgr_pixel[2]), int(bgr_pixel[1]), int(bgr_pixel[0])
    hexcol = f"#{r:02x}{g:02x}{b:02x}"

    # Actualiza interfaz
    idx = len(colores_seleccionados) - 1
    swatch_labels[idx].config(bg=hexcol)
    hsv_labels[idx].config(text=f"HSV: {color_hsv}")

    print(f"🎨 Color {len(colores_seleccionados)} seleccionado (HSV): {color_hsv}")
    print(f"   Rango: {lower} - {upper}")

# ================== EVENTO DE CLICK ==================
def on_click(event):
    """Convierte coordenadas del widget al frame real y selecciona color."""
    global frame_actual
    if frame_actual is None or not hasattr(video_label, "imgtk"):
        return
    disp_w = video_label.imgtk.width()
    disp_h = video_label.imgtk.height()
    fx = int(event.x * frame_actual.shape[1] / disp_w)
    fy = int(event.y * frame_actual.shape[0] / disp_h)
    seleccionar_color_por_coords(fx, fy)

# ================== APERTURA DE CÁMARA ==================
def abrir_camara(preferido=0):
    """Intenta abrir la cámara (con fallback)."""
    print("Intentando abrir cámara...")
    cap = cv2.VideoCapture(preferido, cv2.CAP_DSHOW)
    if cap.isOpened():
        return cap
    cap = cv2.VideoCapture(preferido)
    if cap.isOpened():
        return cap
    for i in range(5):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            return cap
        cap.release()
    return None

cap = abrir_camara(0)
if cap is None:
    print("❌ No se pudo abrir la cámara. Revisa conexión o drivers.")
    sys.exit(1)

# ================== INTERFAZ TKINTER ==================
root = tk.Tk()
root.title("Green Sorted")
root.geometry("1000x600")

# Paneles principales
left_frame = tk.Frame(root)
left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=8)
video_frame = tk.Frame(root)
video_frame.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH, padx=8, pady=8)

# Video
video_label = tk.Label(video_frame)
video_label.pack(expand=True)
video_label.bind("<Button-1>", on_click)

# Swatches (colores seleccionados)
swatches_frame = tk.LabelFrame(left_frame, text="Colores seleccionados")
swatches_frame.pack(fill=tk.X, pady=6)
swatch_labels, hsv_labels = [], []
for i in range(MAX_COLORES):
    row = tk.Frame(swatches_frame)
    row.pack(fill=tk.X, pady=2)
    sw = tk.Label(row, width=6, height=1, bg="#444")
    sw.pack(side=tk.LEFT, padx=4)
    lbl = tk.Label(row, text="HSV: ---", width=20)
    lbl.pack(side=tk.LEFT, padx=4)
    swatch_labels.append(sw)
    hsv_labels.append(lbl)

# Marcadores (contadores por color)
markers_frame = tk.LabelFrame(left_frame, text="Marcadores")
markers_frame.pack(fill=tk.X, pady=6)
labels_marcadores = []
for i in range(MAX_COLORES):
    lbl = ttk.Label(markers_frame, text=f"Color {i+1}: {marcadores[i]}", font=("Arial", 12))
    lbl.pack(anchor="w", padx=6, pady=2)
    labels_marcadores.append(lbl)

# Botones de control
def reset_markers():
    """Reinicia contadores a cero."""
    global marcadores
    marcadores = [0] * MAX_COLORES
    for i in range(MAX_COLORES):
        labels_marcadores[i].config(text=f"Color {i+1}: {marcadores[i]}")

def clear_colors():
    """Borra todos los colores seleccionados."""
    global colores_seleccionados, rangos_hsv, detected_prev
    colores_seleccionados, rangos_hsv = [], []
    detected_prev = [False] * MAX_COLORES
    for i in range(MAX_COLORES):
        swatch_labels[i].config(bg="#444")
        hsv_labels[i].config(text="HSV: ---")

btns_frame = tk.Frame(left_frame)
btns_frame.pack(fill=tk.X, pady=6)
ttk.Button(btns_frame, text="Reset marcadores", command=reset_markers).pack(fill=tk.X, pady=3)
ttk.Button(btns_frame, text="Borrar colores", command=clear_colors).pack(fill=tk.X, pady=3)

# ================== LOOP DE VIDEO ==================
def actualizar_video():
    """Captura, procesa y muestra el video en Tkinter."""
    global frame_actual, marcadores, detected_prev
    ret, frame = cap.read()
    if not ret:
        root.after(30, actualizar_video)
        return

    frame_actual = frame.copy()
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = w//4, h//4, w*3//4, h*3//4
    roi = frame[y1:y2, x1:x2]
    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 255), 2)

    if rangos_hsv:
        hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        for i, (lower, upper) in enumerate(rangos_hsv):
            mask = cv2.inRange(hsv_roi, lower, upper)
            kernel = np.ones((5,5), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_DILATE, kernel)

            # Superponer blanco en zona detectada
            overlay = frame.copy()
            overlay[y1:y2, x1:x2][mask > 0] = (255, 255, 255)
            cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)

            # Conteo
            area_count = cv2.countNonZero(mask)
            is_detected = area_count > MIN_PIXELES
            if is_detected:
                cv2.putText(frame, f"Color {i+1} detectado! ({area_count})",
                            (10, 30+i*28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

            # Debounce: suma solo al pasar de no->sí detectado
            if is_detected and not detected_prev[i]:
                marcadores[i] += 1
                labels_marcadores[i].config(text=f"Color {i+1}: {marcadores[i]}")
                if serial_enabled:
                    try:
                        arduino.write(f"{i+1}\n".encode())
                    except Exception:
                        pass
                detected_prev[i] = True
            elif not is_detected:
                detected_prev[i] = False
    else:
        cv2.putText(frame, "Haz clic sobre el video para seleccionar colores",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,200,200), 2)

    # Convertir frame a formato Tkinter
    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img_pil = Image.fromarray(img)
    imgtk = ImageTk.PhotoImage(image=img_pil)
    video_label.imgtk = imgtk
    video_label.config(image=imgtk)

    root.after(30, actualizar_video)

# ================== CIERRE SEGURO ==================
def cerrar():
    try: cap.release()
    except: pass
    try:
        if serial_enabled and arduino: arduino.close()
    except: pass
    root.destroy()

root.protocol("WM_DELETE_WINDOW", cerrar)

# ================== INICIO ==================
actualizar_video()
root.mainloop()
