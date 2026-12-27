#!/usr/bin/env python3
"""Калькулятор с GUI"""

import tkinter as tk
from tkinter import messagebox
import math

class Calculator:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Калькулятор")
        self.root.geometry("300x400")
        
        self.expression = ""
        self.create_widgets()
    
    def create_widgets(self):
        # Поле ввода
        self.display_var = tk.StringVar()
        self.display = tk.Entry(
            self.root, textvariable=self.display_var,
            font=('Arial', 16), justify='right', state='readonly'
        )
        self.display.pack(fill=tk.X, padx=10, pady=10)
        
        # Кнопки
        button_frame = tk.Frame(self.root)
        button_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        buttons = [
            ['C', '/', '*', '-'],
            ['7', '8', '9', '+'],
            ['4', '5', '6', '='],
            ['1', '2', '3', '0'],
            ['.', '√', '^', 'π']
        ]
        
        for i, row in enumerate(buttons):
            for j, btn_text in enumerate(row):
                btn = tk.Button(
                    button_frame, text=btn_text, font=('Arial', 12),
                    command=lambda t=btn_text: self.button_click(t)
                )
                btn.grid(row=i, column=j, sticky='nsew', padx=2, pady=2)
        
        for i in range(5):
            button_frame.grid_rowconfigure(i, weight=1)
        for j in range(4):
            button_frame.grid_columnconfigure(j, weight=1)
    
    def button_click(self, char):
        try:
            if char == '=':
                result = eval(self.expression.replace('^', '**').replace('√', 'math.sqrt').replace('π', str(math.pi)))
                self.expression = str(result)
            elif char == 'C':
                self.expression = ""
            elif char == '√':
                self.expression += "math.sqrt("
            elif char == 'π':
                self.expression += str(math.pi)
            else:
                self.expression += char
            
            self.display_var.set(self.expression if self.expression else "0")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Некорректное выражение: {e}")
            self.expression = ""
            self.display_var.set("0")
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    calculator = Calculator()
    calculator.run()
