"""Interfaz táctil de la calculadora."""
from datetime import datetime
from pathlib import Path
import sqlite3

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.utils import get_color_from_hex


def iniciar_movil(calcular, abrir_historial):
    class Calculadora(App):
        title = "Calculadora"
        icon = "calcu.png"

        def boton(self, texto, accion, color="#2D514B"):
            boton = Button(text=texto, font_size="20sp", background_normal="",
                           background_color=get_color_from_hex(color))
            boton.bind(on_release=lambda _: accion())
            return boton

        def build(self):
            from kivy.core.window import Window
            Window.clearcolor = get_color_from_hex("#132D29")
            self.db = abrir_historial(Path(self.user_data_dir) / "historial.sqlite3")
            self.operacion = ""
            self.terminado = False
            self.vistas = ScreenManager()
            teclado = Screen(name="teclado")
            panel = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))
            cabecera = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
            cabecera.add_widget(Image(source="calcu.png", size_hint_x=None, width=dp(44)))
            cabecera.add_widget(Label(text="Calculadora", font_size="20sp"))
            cabecera.add_widget(self.boton("Historial", self.historial))
            panel.add_widget(cabecera)
            self.visor = Label(text="0", font_size="32sp", halign="right", valign="middle",
                               shorten=True, shorten_from="left")
            self.visor.bind(size=self.visor.setter("text_size"))
            panel.add_widget(self.visor)
            self.estado = Label(text="", size_hint_y=None, height=dp(34), font_size="14sp")
            panel.add_widget(self.estado)
            teclas = GridLayout(cols=4, spacing=dp(6), size_hint_y=3)
            for tecla in "C()⌫789÷456×123-0,=+":
                color = "#39724A" if tecla == "=" else "#42665A" if tecla in "+-÷×" else "#284740"
                teclas.add_widget(self.boton(tecla, lambda t=tecla: self.pulsar(t), color))
            panel.add_widget(teclas)
            teclado.add_widget(panel)
            self.vistas.add_widget(teclado)
            registros = Screen(name="historial")
            panel = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(6))
            volver = self.boton("Volver a la calculadora", self.volver)
            volver.size_hint_y = None
            volver.height = dp(48)
            panel.add_widget(volver)
            scroll = ScrollView()
            self.lista = GridLayout(cols=1, size_hint_y=None)
            self.lista.bind(minimum_height=self.lista.setter("height"))
            scroll.add_widget(self.lista)
            panel.add_widget(scroll)
            registros.add_widget(panel)
            self.vistas.add_widget(registros)
            return self.vistas

        def volver(self):
            self.vistas.current = "teclado"

        def pulsar(self, tecla):
            self.estado.text = ""
            if tecla == "=":
                try:
                    resultado = calcular(self.operacion)
                    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
                    with self.db:
                        self.db.execute("INSERT INTO calculos(operacion, resultado, fecha) VALUES (?, ?, ?)",
                                        (self.operacion, resultado, fecha))
                except (ArithmeticError, SyntaxError, ValueError):
                    self.estado.text = "Revisa la operación."
                    return
                except sqlite3.Error:
                    self.estado.text = "No se pudo guardar el cálculo."
                    return
                self.operacion = resultado
                self.terminado = True
            else:
                if tecla == "C":
                    self.operacion = ""
                elif tecla == "⌫":
                    self.operacion = self.operacion[:-1]
                else:
                    if self.terminado and tecla not in "+-×÷":
                        self.operacion = ""
                    if len(self.operacion) < 200:
                        self.operacion += tecla
                self.terminado = False
            self.visor.text = self.operacion or "0"

        def historial(self):
            self.lista.clear_widgets()
            for op, res, fecha in self.db.execute("SELECT operacion, resultado, fecha FROM calculos ORDER BY id DESC"):
                self.lista.add_widget(Label(text=f"{op} = {res}\n{fecha or ''}",
                                            size_hint_y=None, height=dp(64)))
            if not self.lista.children:
                self.lista.add_widget(Label(text="Aún no hay operaciones.", size_hint_y=None, height=dp(64)))
            self.vistas.current = "historial"

        def on_pause(self):
            return True

        def on_stop(self):
            self.db.close()

    Calculadora().run()
