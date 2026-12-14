"""Calculadora de escritorio. Ejecutar con: python main.py"""
import ast
import operator
import re
import sqlite3
from decimal import Decimal, DecimalException
from datetime import datetime
from pathlib import Path

ARCHIVO = Path(__file__).with_name("historial.sqlite3")
OPERACIONES = {ast.Add: operator.add, ast.Sub: operator.sub,
               ast.Mult: operator.mul, ast.Div: operator.truediv}


def calcular(texto):
    expresion = texto.strip().replace(",", ".").replace("×", "*").replace("÷", "/")
    if len(expresion) > 200 or not re.fullmatch(r"[0-9. ()+*/-]+", expresion):
        raise ValueError("Escribe una operación, por ejemplo 12,5 × 4.")

    def valor(nodo):
        if isinstance(nodo, ast.Constant) and type(nodo.value) in (int, float):
            return Decimal(ast.get_source_segment(expresion, nodo))
        if isinstance(nodo, ast.BinOp) and type(nodo.op) in OPERACIONES:
            return OPERACIONES[type(nodo.op)](valor(nodo.left), valor(nodo.right))
        if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.UAdd, ast.USub)):
            numero = valor(nodo.operand)
            return -numero if isinstance(nodo.op, ast.USub) else numero
        raise ValueError("Usa suma, resta, multiplicación o división.")

    resultado = format(valor(ast.parse(expresion, mode="eval").body), "f")
    if "." in resultado:
        resultado = resultado.rstrip("0").rstrip(".")
    return resultado.replace(".", ",")


FONDO = "#f2f1eb"
TINTA = "#193a36"
ACENTO = "#b9e997"


def abrir_historial(ruta):
    db = sqlite3.connect(ruta)
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS calculos (id INTEGER PRIMARY KEY, operacion TEXT, resultado TEXT, fecha TEXT)")
            # La primera versión guardaba operaciones sin fecha.
            if "fecha" not in {col[1] for col in db.execute("PRAGMA table_info(calculos)")}:
                db.execute("ALTER TABLE calculos ADD COLUMN fecha TEXT")
        return db
    except sqlite3.Error:
        db.close()
        raise


def iniciar():
    try:
        import tkinter as tk
        from tkinter import messagebox, ttk
    except ImportError:
        import sys
        if sys.platform != "win32":
            raise SystemExit("Activa Tkinter en tu instalación de Python para abrir la ventana.")
        iniciar_windows()
        return
    ventana = tk.Tk()
    ventana.title("Calculadora")
    ventana.configure(bg=FONDO)
    ancho = min(1040, int(ventana.winfo_screenwidth() * .88))
    alto = min(700, int(ventana.winfo_screenheight() * .84))
    ventana.geometry(f"{ancho}x{alto}")
    ventana.minsize(min(370, ancho), min(440, alto))

    estilo = ttk.Style(ventana)
    estilo.theme_use("clam")
    estilo.configure("Treeview", background="#ffffff", fieldbackground="#ffffff",
                     foreground=TINTA, rowheight=38, font=("Segoe UI", 10), borderwidth=0)
    estilo.configure("Treeview.Heading", background="#e5ede4", foreground=TINTA,
                     font=("Segoe UI", 10, "bold"), relief="flat")
    estilo.map("Treeview", background=[("selected", "#cce8c0")],
               foreground=[("selected", TINTA)])

    cabecera = tk.Frame(ventana, bg=FONDO)
    cabecera.pack(fill="x", padx=16, pady=(12, 8))
    titulo = tk.Label(cabecera, text="Calculadora", bg=FONDO, fg=TINTA,
                      font=("Segoe UI", 20, "bold"))
    titulo.pack(side="left")
    cuerpo = tk.Frame(ventana, bg=FONDO)
    cuerpo.pack(fill="both", expand=True, padx=16, pady=(0, 14))
    cuerpo.rowconfigure(0, weight=1)
    cuerpo.columnconfigure(0, weight=1)
    panel = tk.Frame(cuerpo, bg=TINTA, padx=12, pady=12)
    panel.columnconfigure(0, weight=1)
    panel.rowconfigure(2, weight=1)
    visor = tk.Frame(panel, bg="#102d2a", padx=14, pady=8)
    visor.grid(row=0, column=0, sticky="ew")
    anterior = tk.StringVar(value="Operación")
    tk.Label(visor, textvariable=anterior, anchor="e", width=1, bg="#102d2a",
             fg="#a7c6b5", font=("Segoe UI", 10)).pack(fill="x")
    pantalla = tk.Entry(visor, bg="#102d2a", fg="#f6faf3", insertbackground=ACENTO,
                        selectbackground="#487060", selectforeground="white",
                        relief="flat", font=("Segoe UI", 30), justify="right", width=1)
    pantalla.pack(fill="x")
    aviso = tk.StringVar()
    tk.Label(panel, textvariable=aviso, bg=TINTA, fg="#ffe0a8", anchor="w",
             wraplength=310, font=("Segoe UI", 9)).grid(row=1, column=0, sticky="ew")
    teclas_panel = tk.Frame(panel, bg=TINTA)
    teclas_panel.grid(row=2, column=0, sticky="nsew")
    for i in range(4):
        teclas_panel.columnconfigure(i, weight=1, uniform="col")
    for i in range(5):
        teclas_panel.rowconfigure(i, weight=1, uniform="fila")

    historial = tk.Frame(cuerpo, bg="white", padx=12, pady=12)
    historial.columnconfigure(0, weight=1)
    historial.rowconfigure(1, weight=1)
    tk.Label(historial, text="Historial", bg="white", fg=TINTA,
             font=("Segoe UI", 16, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 10))
    lista = ttk.Treeview(historial, columns=("operacion", "resultado"), show="headings",
                         selectmode="browse", height=3)
    for clave, nombre, ancho_col in (("operacion", "Operación", 136), ("resultado", "Resultado", 85)):
        lista.heading(clave, text=nombre, anchor="w")
        lista.column(clave, width=ancho_col, minwidth=55, anchor="w")
    lista.grid(row=1, column=0, sticky="nsew")
    barra = ttk.Scrollbar(historial, command=lista.yview)
    barra.grid(row=1, column=1, sticky="ns")
    lista.configure(yscrollcommand=barra.set)
    detalle = tk.StringVar(value="Aquí aparecerán tus cálculos.")
    tk.Label(historial, textvariable=detalle, anchor="w", justify="left", bg="white",
             fg="#476459", wraplength=260).grid(row=2, column=0, sticky="ew", pady=(8, 0))
    fechas = {}
    try:
        db = abrir_historial(ARCHIVO)
        for ident, op, res, fecha in db.execute("SELECT id, operacion, resultado, fecha FROM calculos ORDER BY id DESC"):
            lista.insert("", "end", iid=str(ident), values=(op, res))
            fechas[str(ident)] = fecha
    except sqlite3.Error as error:
        messagebox.showerror("Historial", f"No se pudo abrir el historial.\n{error}")
        ventana.destroy()
        return
    if fechas:
        detalle.set("Selecciona un cálculo para ver su fecha.")

    def ver_fecha(evento):
        seleccion = lista.selection()
        if seleccion:
            detalle.set(fechas[seleccion[0]] or "Operación anterior sin fecha registrada.")
    lista.bind("<<TreeviewSelect>>", ver_fecha)

    compacto = None
    viendo_historial = False

    def distribuir():
        panel.grid_remove()
        historial.grid_remove()
        if compacto:
            cuerpo.columnconfigure(1, weight=0)
            cambio.configure(text="Calculadora" if viendo_historial else "Historial")
            cambio.pack(side="right")
            visible = historial if viendo_historial else panel
            visible.grid(row=0, column=0, sticky="nsew")
        else:
            cambio.pack_forget()
            cuerpo.columnconfigure(1, weight=1)
            cuerpo.columnconfigure(0, weight=2)
            panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
            historial.grid(row=0, column=1, sticky="nsew")

    def alternar():
        nonlocal viendo_historial
        viendo_historial = not viendo_historial
        distribuir()
        if not viendo_historial:
            pantalla.focus_set()

    cambio = ttk.Button(cabecera, command=alternar)
    def ajustar(evento):
        nonlocal compacto
        if evento.widget is ventana and compacto != (evento.width < 760):
            compacto = evento.width < 760
            distribuir()

    ventana.bind("<Configure>", ajustar)
    compacto = ancho < 760
    distribuir()

    def pulsar(tecla):
        aviso.set("")
        if tecla == "=":
            operacion = pantalla.get().strip()
            try:
                resultado = calcular(operacion)
                with db:
                    fecha = datetime.now().strftime("%d/%m/%Y · %H:%M:%S")
                    fila = db.execute("INSERT INTO calculos (operacion, resultado, fecha) VALUES (?, ?, ?)",
                                      (operacion, resultado, fecha))
            except (ZeroDivisionError, DecimalException):
                aviso.set("No se puede dividir entre cero o representar el resultado.")
                return
            except SyntaxError:
                aviso.set("Revisa los números, signos y paréntesis.")
                return
            except ValueError as error:
                aviso.set(str(error))
                return
            except sqlite3.Error as error:
                aviso.set(f"No se pudo guardar el cálculo: {error}")
                return
            ident = str(fila.lastrowid)
            fechas[ident] = fecha
            lista.insert("", 0, iid=ident, values=(operacion, resultado))
            lista.selection_set(ident)
            anterior.set(f"{operacion} =")
            lista.yview_moveto(0)
            pantalla.delete(0, "end")
            pantalla.insert(0, resultado)
            pantalla.selection_range(0, "end")
            pantalla.icursor("end")
        elif tecla == "C":
            anterior.set("Operación")
            pantalla.delete(0, "end")
        elif tecla == "⌫":
            if pantalla.selection_present():
                pantalla.delete("sel.first", "sel.last")
            elif pantalla.index("insert") > 0:
                pantalla.delete(pantalla.index("insert") - 1)
        else:
            if pantalla.selection_present():
                if tecla in "+-×÷*/":
                    pantalla.selection_clear()
                    pantalla.icursor("end")
                else:
                    pantalla.delete("sel.first", "sel.last")
            pantalla.insert("insert", tecla)
        pantalla.focus_set()

    filas = ["C()⌫", "789÷", "456×", "123-", "0,=+"]
    for fila, teclas in enumerate(filas, start=1):
        for columna, tecla in enumerate(teclas):
            color = "#34544e" if tecla in "C()⌫" else "#24453f"
            letra = "#ffffff"
            if tecla in "+-×÷":
                color, letra = "#d7e3d2", TINTA
            elif tecla == "=":
                color, letra = ACENTO, "#12372a"
            tk.Button(teclas_panel, text=tecla, command=lambda t=tecla: pulsar(t),
                      bg=color, fg=letra, activebackground="#91bf9b", activeforeground=TINTA,
                      relief="flat", borderwidth=0, cursor="hand2", font=("Segoe UI", 17),
                      highlightthickness=0).grid(row=fila-1, column=columna, sticky="nsew",
                                                 padx=3, pady=3)
    for simbolo in ("plus", "minus", "asterisk", "slash"):
        def continuar(evento):
            pulsar(evento.char)
            return "break"
        pantalla.bind(f"<KeyPress-{simbolo}>", continuar)
    pantalla.bind("<Return>", lambda evento: pulsar("="))
    pantalla.bind("<KP_Enter>", lambda evento: pulsar("="))
    pantalla.bind("<Escape>", lambda evento: pulsar("C"))
    pantalla.focus_set()
    try:
        ventana.mainloop()
    finally:
        db.close()


def iniciar_windows():
    """Ventana nativa para instalaciones de Windows que no incluyen Tkinter."""
    import ctypes as c
    from ctypes import wintypes as w
    import struct

    ui = c.WinDLL("user32", use_last_error=True)
    gdi = c.WinDLL("gdi32", use_last_error=True)
    kernel = c.WinDLL("kernel32", use_last_error=True)
    ptr = c.c_ssize_t
    callback = c.WINFUNCTYPE(ptr, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

    def api(lib, nombre, devuelve, *tipos):
        funcion = getattr(lib, nombre)
        funcion.restype = devuelve
        funcion.argtypes = tipos
        return funcion

    dialogo = api(ui, "DialogBoxIndirectParamW", ptr, w.HINSTANCE, c.c_void_p,
                  w.HWND, callback, ptr)
    modulo = api(kernel, "GetModuleHandleW", w.HINSTANCE, w.LPCWSTR)(None)
    crear = api(ui, "CreateWindowExW", w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR,
                w.DWORD, c.c_int, c.c_int, c.c_int, c.c_int, w.HWND, w.HMENU,
                w.HINSTANCE, c.c_void_p)
    mensaje = api(ui, "SendMessageW", ptr, w.HWND, w.UINT, w.WPARAM, ptr)
    mover = api(ui, "MoveWindow", w.BOOL, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.BOOL)
    escribir = api(ui, "SetWindowTextW", w.BOOL, w.HWND, w.LPCWSTR)
    leer = api(ui, "GetWindowTextW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
    foco = api(ui, "SetFocus", w.HWND, w.HWND)
    cerrar = api(ui, "EndDialog", w.BOOL, w.HWND, ptr)
    rectangulo = api(ui, "GetClientRect", w.BOOL, w.HWND, c.POINTER(w.RECT))
    fuente = api(gdi, "CreateFontW", w.HANDLE, *([c.c_int] * 5), *([w.DWORD] * 8), w.LPCWSTR)
    liberar = api(gdi, "DeleteObject", w.BOOL, w.HANDLE)
    normal = fuente(-18, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
    grande = fuente(-32, 0, 0, 0, 500, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
    teclas = "C()⌫789÷456×123-0,=+"
    controles = {}
    db = abrir_historial(ARCHIVO)

    def agregar(hwnd, ident, clase, texto, estilo=0, borde=0):
        control = crear(borde, clase, texto, 0x50000000 | estilo, 0, 0, 1, 1,
                        hwnd, ident, modulo, None)
        if not control:
            raise c.WinError(c.get_last_error())
        controles[ident] = control
        mensaje(control, 0x30, grande if ident == 10 else normal, 1)

    def distribuir(hwnd):
        r = w.RECT()
        rectangulo(hwnd, c.byref(r))
        ancho, alto = r.right, r.bottom
        lado = ancho >= 640
        parte = int(ancho * .55) if lado else ancho
        base = alto if lado else int(alto * .68)
        def poner(i, x, y, a, h):
            mover(controles[i], x, y, max(1, a), max(1, h), True)
        poner(11, 16, 10, parte-32, 25)
        poner(10, 16, 39, parte-32, 47)
        poner(12, 16, 90, parte-32, 25)
        for n in range(20):
            y, x = divmod(n, 4)
            paso = (parte-28) / 4
            fila = max(12, (base-130) / 5)
            poner(100+n, 16+int(x*paso), 118+int(y*fila), int(paso)-5, int(fila)-4)
        x, y = (parte, 10) if lado else (16, base)
        poner(13, x, y, ancho-x-16, 25)
        poner(14, x, y+31, ancho-x-16, alto-y-46)

    def insertar(op, resultado, fecha):
        linea = f"{op} = {resultado}" + (f"     ·     {fecha}" if fecha else "")
        cadena = c.create_unicode_buffer(linea)
        mensaje(controles[14], 0x181, 0, c.addressof(cadena))

    def pulsar(tecla):
        entrada = controles[10]
        texto = c.create_unicode_buffer(201)
        leer(entrada, texto, len(texto))
        op = texto.value
        escribir(controles[12], "")
        if tecla == "=":
            try:
                res = calcular(op)
                fecha = datetime.now().strftime("%d/%m/%Y · %H:%M:%S")
                with db:
                    db.execute("INSERT INTO calculos (operacion, resultado, fecha) VALUES (?, ?, ?)",
                               (op, res, fecha))
            except (ValueError, SyntaxError, ArithmeticError):
                escribir(controles[12], "Revisa la operación o la división entre cero.")
                return
            except sqlite3.Error:
                escribir(controles[12], "No se pudo guardar el historial.")
                return
            insertar(op, res, fecha)
            escribir(entrada, res)
            mensaje(entrada, 0xB1, 0, -1)
        elif tecla == "C":
            escribir(entrada, "")
        else:
            seleccion = mensaje(entrada, 0xB0, 0, 0)
            a, b = seleccion & 65535, seleccion >> 16
            if tecla == "⌫":
                if a == b:
                    a = max(0, a-1)
                tecla = ""
            elif tecla in "+-×÷" and a == 0 and b == len(op):
                a = b
            nuevo = op[:a] + tecla + op[b:]
            if len(nuevo) <= 200:
                escribir(entrada, nuevo)
                mensaje(entrada, 0xB1, a+len(tecla), a+len(tecla))
        foco(entrada)

    fallos = []
    @callback
    def eventos(hwnd, evento, wp, lp):
        try:
            if evento == 0x110:  # WM_INITDIALOG
                agregar(hwnd, 11, "STATIC", "Calculadora")
                agregar(hwnd, 10, "EDIT", "", 0x10082, 0x200)
                mensaje(controles[10], 0xC5, 200, 0)
                agregar(hwnd, 12, "STATIC", "")
                agregar(hwnd, 13, "STATIC", "Historial")
                agregar(hwnd, 14, "LISTBOX", "", 0x200000 | 0x100000 | 0x100, 0x200)
                mensaje(controles[14], 0x194, 2400, 0)
                for n, tecla in enumerate(teclas):
                    agregar(hwnd, 100+n, "BUTTON", tecla, 0x10000)
                for fila in db.execute("SELECT operacion, resultado, fecha FROM calculos ORDER BY id"):
                    insertar(*fila)
                distribuir(hwnd)
                foco(controles[10])
                return 0
            if evento == 5 and len(controles) == 25:
                distribuir(hwnd)
            elif evento == 0x111:
                ident = wp & 65535
                if 100 <= ident < 120:
                    pulsar(teclas[ident-100])
                elif ident == 1:
                    pulsar("=")
                elif ident == 2:
                    pulsar("C")
                return 1
            elif evento == 0x10:
                cerrar(hwnd, 0)
                return 1
        except Exception as error:
            fallos.append(error)
            cerrar(hwnd, -1)
        return 0

    # Diálogo Unicode redimensionable, con título y botones de minimizar y maximizar.
    plantilla = struct.pack("<IIHhhhhHH", 0x10CF0800, 0, 0, 0, 0, 495, 300, 0, 0)
    plantilla += "Calculadora\0".encode("utf-16-le")
    try:
        buffer = c.create_string_buffer(plantilla)
        resultado = dialogo(modulo, buffer, None, eventos, 0)
        if fallos:
            raise fallos[0]
        if resultado == -1:
            raise c.WinError(c.get_last_error())
    finally:
        db.close()
        liberar(normal)
        liberar(grande)


if __name__ == "__main__":
    import os
    if "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ:
        from movil import iniciar_movil
        iniciar_movil(calcular, abrir_historial)
    else:
        iniciar()
