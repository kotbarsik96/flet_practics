import flet as ft
from view.BaseView import BaseView
from Core import System
from Events import AppEvents

class Task5_9View(BaseView):
    def __init__(self, page, system, events):
        super().__init__(page, system, events)
        
        self.title = "Задание 5.9"
        
    def on_mounted(self):
        self.build_view()
        
    def on_unmount(self):
        pass
    
    def build_view(self):
        self.view = ft.Container()