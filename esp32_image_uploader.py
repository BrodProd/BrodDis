import serial
import time
import os
from PIL import Image, ImageSequence, ImageTk, ImageDraw, ImageOps
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import threading
import math

class ImageEditor:
    def __init__(self, parent):
        self.parent = parent
        self.image = None
        self.original_image = None
        self.display_image = None
        self.zoom_level = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.is_panning = False
        self.start_x = 0
        self.start_y = 0
        self.crop_area = None
        self.target_size = (240, 320)
        self.crop_select_mode = False
        self.drawing_crop = False
        self.crop_start_x = 0
        self.crop_start_y = 0
        self.temp_crop_end_x = 0
        self.temp_crop_end_y = 0
        
        # Создаем окно редактора
        self.window = tk.Toplevel(parent.root)
        self.window.title("Image Editor - Crop to 240x320")
        self.window.geometry("900x700")
        
        # Создаем фреймы
        top_frame = tk.Frame(self.window)
        top_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)
        
        left_frame = tk.Frame(self.window)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        right_frame = tk.Frame(self.window, width=250)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=5, pady=5)
        
        status_frame = tk.Frame(self.window)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=5)
        
        # Кнопки управления вверху
        btn_frame = tk.Frame(top_frame)
        btn_frame.pack()
        
        tk.Button(btn_frame, text="📁 Load Image", command=self.load_image, width=15).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="🔍 Fit to Screen", command=self.fit_to_screen, width=15).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="➕ Zoom In", command=self.zoom_in, width=10).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="➖ Zoom Out", command=self.zoom_out, width=10).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="🔄 Reset", command=self.reset_view, width=10).pack(side=tk.LEFT, padx=2)
        
        # Холст для отображения изображения
        self.canvas = tk.Canvas(left_frame, bg="gray", cursor="cross")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Привязка событий мыши
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)
        
        # Панель инструментов справа
        tk.Label(right_frame, text="Tools", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Кнопки обрезки
        crop_frame = tk.LabelFrame(right_frame, text="Crop Tools", padx=10, pady=10)
        crop_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(crop_frame, text="🟩 Select Crop Area", 
                 command=self.set_crop_mode, width=20,
                 bg="lightblue").pack(pady=5)
        
        tk.Button(crop_frame, text="📐 Auto-Crop Center", 
                 command=self.auto_crop_center, width=20,
                 bg="lightyellow").pack(pady=5)
        
        tk.Button(crop_frame, text="✂️ Crop & Resize", 
                 command=self.crop_and_resize, width=20,
                 bg="lightgreen").pack(pady=5)
        
        # Инструменты перемещения
        move_frame = tk.LabelFrame(right_frame, text="Navigation", padx=10, pady=10)
        move_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(move_frame, text="⬆️ Move Up", 
                 command=lambda: self.move_image(0, -50), width=20).pack(pady=2)
        tk.Button(move_frame, text="⬇️ Move Down", 
                 command=lambda: self.move_image(0, 50), width=20).pack(pady=2)
        tk.Button(move_frame, text="⬅️ Move Left", 
                 command=lambda: self.move_image(-50, 0), width=20).pack(pady=2)
        tk.Button(move_frame, text="➡️ Move Right", 
                 command=lambda: self.move_image(50, 0), width=20).pack(pady=2)
        
        # Отправка
        send_frame = tk.LabelFrame(right_frame, text="Export", padx=10, pady=10)
        send_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(send_frame, text="🚀 Send to ESP32", 
                 command=self.send_to_esp32, width=20,
                 bg="lightcoral").pack(pady=5)
        
        tk.Button(send_frame, text="💾 Save Image", 
                 command=self.save_image, width=20,
                 bg="lightgray").pack(pady=5)
        
        # Информация
        info_frame = tk.LabelFrame(right_frame, text="Image Info", padx=10, pady=10)
        info_frame.pack(fill=tk.X, pady=10)
        
        self.info_text = tk.Text(info_frame, height=8, width=25)
        self.info_text.pack()
        
        # Статусная строка
        self.status_label = tk.Label(status_frame, text="Load an image to start editing", anchor=tk.W)
        self.status_label.pack(fill=tk.X)
    
    def load_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.gif")]
        )
        
        if file_path:
            try:
                self.image = Image.open(file_path)
                self.original_image = self.image.copy()
                
                # Конвертируем в RGB если нужно
                if self.image.mode != 'RGB':
                    self.image = self.image.convert('RGB')
                
                self.zoom_level = 1.0
                self.offset_x = 0
                self.offset_y = 0
                self.crop_area = None
                self.crop_select_mode = False
                
                self.update_display()
                self.update_info()
                self.update_status(f"Loaded: {os.path.basename(file_path)} ({self.image.width}x{self.image.height})")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {e}")
    
    def update_display(self):
        if self.image:
            # Применяем масштабирование
            display_size = (int(self.image.width * self.zoom_level), 
                          int(self.image.height * self.zoom_level))
            
            if display_size[0] > 0 and display_size[1] > 0:
                resized_image = self.image.resize(display_size, Image.Resampling.LANCZOS)
            else:
                resized_image = self.image
            
            # Создаем изображение для отображения
            self.display_image = ImageTk.PhotoImage(resized_image)
            
            # Очищаем холст
            self.canvas.delete("all")
            
            # Отображаем изображение с учетом смещения
            self.canvas.create_image(
                self.offset_x + self.canvas.winfo_width() // 2,
                self.offset_y + self.canvas.winfo_height() // 2,
                image=self.display_image,
                anchor=tk.CENTER
            )
            
            # Рисуем сетку целевого размера (240x320)
            self.draw_target_grid()
            
            # Рисуем область обрезки если есть
            if self.crop_area:
                self.draw_crop_area()
            
            # Рисуем временную область обрезки если рисуем
            if self.drawing_crop:
                self.draw_temp_crop_area()
    
    def draw_target_grid(self):
        """Рисует сетку целевого размера 240x320"""
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width > 0 and canvas_height > 0:
            # Центр холста
            center_x = canvas_width // 2 + self.offset_x
            center_y = canvas_height // 2 + self.offset_y
            
            # Размеры в текущем масштабе
            target_width = 240 * self.zoom_level
            target_height = 320 * self.zoom_level
            
            # Рисуем прямоугольник целевого размера
            x1 = center_x - target_width // 2
            y1 = center_y - target_height // 2
            x2 = center_x + target_width // 2
            y2 = center_y + target_height // 2
            
            # Внешний прямоугольник (красный)
            self.canvas.create_rectangle(
                x1, y1, x2, y2,
                outline="red", width=2, dash=(5, 5),
                tags="target_rect"
            )
            
            # Внутренний прямоугольник (зеленый)
            self.canvas.create_rectangle(
                x1 + 2, y1 + 2, x2 - 2, y2 - 2,
                outline="green", width=1,
                tags="target_rect"
            )
            
            # Подпись
            self.canvas.create_text(
                x1 + 10, y1 + 15,
                text="240x320",
                fill="red",
                font=("Arial", 10, "bold"),
                anchor=tk.NW,
                tags="target_rect"
            )
    
    def draw_crop_area(self):
        """Рисует область обрезки"""
        x1, y1, x2, y2 = self.crop_area
        
        # Конвертируем координаты изображения в координаты холста
        img_x1, img_y1 = self.convert_to_canvas(x1, y1)
        img_x2, img_y2 = self.convert_to_canvas(x2, y2)
        
        # Рисуем прямоугольник обрезки
        self.canvas.create_rectangle(
            img_x1, img_y1, img_x2, img_y2,
            outline="yellow", width=3,
            tags="crop_rect"
        )
        
        # Заливка (полупрозрачная)
        self.canvas.create_rectangle(
            img_x1, img_y1, img_x2, img_y2,
            fill="yellow", stipple="gray50",
            tags="crop_rect"
        )
        
        # Размеры области обрезки
        crop_width = x2 - x1
        crop_height = y2 - y1
        self.canvas.create_text(
            img_x1 + 5, img_y1 + 5,
            text=f"{crop_width}x{crop_height}",
            fill="white",
            font=("Arial", 10, "bold"),
            anchor=tk.NW,
            tags="crop_rect"
        )
    
    def draw_temp_crop_area(self):
        """Рисует временную область обрезки при рисовании"""
        # Конвертируем координаты
        x1, y1 = self.convert_to_canvas(self.crop_start_x, self.crop_start_y)
        x2, y2 = self.convert_to_canvas(self.temp_crop_end_x, self.temp_crop_end_y)
        
        # Рисуем временный прямоугольник
        self.canvas.create_rectangle(
            x1, y1, x2, y2,
            outline="cyan", width=2, dash=(3, 3),
            tags="temp_crop"
        )
    
    def convert_to_canvas(self, img_x, img_y):
        """Конвертирует координаты изображения в координаты холста"""
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        center_x = canvas_width // 2 + self.offset_x
        center_y = canvas_height // 2 + self.offset_y
        
        canvas_x = center_x + (img_x - self.image.width // 2) * self.zoom_level
        canvas_y = center_y + (img_y - self.image.height // 2) * self.zoom_level
        
        return canvas_x, canvas_y
    
    def convert_to_image_x(self, canvas_x):
        """Конвертирует координату X холста в координату X изображения"""
        if not self.image:
            return 0
        canvas_width = self.canvas.winfo_width()
        center_x = canvas_width // 2 + self.offset_x
        return int((canvas_x - center_x) / self.zoom_level + self.image.width // 2)
    
    def convert_to_image_y(self, canvas_y):
        """Конвертирует координату Y холста в координату Y изображения"""
        if not self.image:
            return 0
        canvas_height = self.canvas.winfo_height()
        center_y = canvas_height // 2 + self.offset_y
        return int((canvas_y - center_y) / self.zoom_level + self.image.height // 2)
    
    def on_mouse_down(self, event):
        if self.crop_select_mode and self.image:
            # Начинаем рисовать область обрезки
            self.crop_start_x = self.convert_to_image_x(event.x)
            self.crop_start_y = self.convert_to_image_y(event.y)
            self.crop_area = None
            self.temp_crop_end_x = self.crop_start_x
            self.temp_crop_end_y = self.crop_start_y
            self.drawing_crop = True
            self.update_status("Drag to select crop area...")
        else:
            # Обычное перемещение
            self.is_panning = True
            self.start_x = event.x
            self.start_y = event.y
    
    def on_mouse_drag(self, event):
        if self.drawing_crop:
            # Обновляем временную область обрезки
            self.temp_crop_end_x = self.convert_to_image_x(event.x)
            self.temp_crop_end_y = self.convert_to_image_y(event.y)
            self.update_display()
        elif self.is_panning:
            dx = event.x - self.start_x
            dy = event.y - self.start_y
            self.offset_x += dx
            self.offset_y += dy
            self.start_x = event.x
            self.start_y = event.y
            self.update_display()
    
    def on_mouse_up(self, event):
        if self.drawing_crop:
            # Завершаем рисование области обрезки
            end_x = self.convert_to_image_x(event.x)
            end_y = self.convert_to_image_y(event.y)
            
            # Убеждаемся, что координаты корректные
            x1 = min(self.crop_start_x, end_x)
            y1 = min(self.crop_start_y, end_y)
            x2 = max(self.crop_start_x, end_x)
            y2 = max(self.crop_start_y, end_y)
            
            # Ограничиваем размерами изображения
            x1 = max(0, min(x1, self.image.width - 1))
            y1 = max(0, min(y1, self.image.height - 1))
            x2 = max(0, min(x2, self.image.width - 1))
            x2 = max(x1 + 10, x2)  # Минимальная ширина 10 пикселей
            y2 = max(0, min(y2, self.image.height - 1))
            y2 = max(y1 + 10, y2)  # Минимальная высота 10 пикселей
            
            self.crop_area = (int(x1), int(y1), int(x2), int(y2))
            self.drawing_crop = False
            self.crop_select_mode = False
            
            crop_width = x2 - x1
            crop_height = y2 - y1
            self.update_display()
            self.update_info()
            self.update_status(f"Crop area selected: {crop_width}x{crop_height}")
            
        self.is_panning = False
    
    def on_mouse_wheel(self, event):
        # Масштабирование колесиком мыши
        zoom_factor = 1.1
        old_zoom = self.zoom_level
        
        if event.delta > 0:
            self.zoom_level *= zoom_factor
        else:
            self.zoom_level /= zoom_factor
        
        # Ограничиваем масштаб
        self.zoom_level = max(0.01, min(10.0, self.zoom_level))
        
        # Корректируем смещение для zoom к курсору
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # Координаты курсора относительно центра
        mouse_x_rel = event.x - canvas_width // 2 - self.offset_x
        mouse_y_rel = event.y - canvas_height // 2 - self.offset_y
        
        # Корректируем смещение
        self.offset_x += mouse_x_rel * (1 - old_zoom / self.zoom_level)
        self.offset_y += mouse_y_rel * (1 - old_zoom / self.zoom_level)
        
        self.update_display()
    
    def fit_to_screen(self):
        if self.image:
            canvas_width = self.canvas.winfo_width() - 20
            canvas_height = self.canvas.winfo_height() - 20
            
            if canvas_width > 0 and canvas_height > 0:
                # Вычисляем масштаб чтобы вместить изображение
                scale_w = canvas_width / self.image.width
                scale_h = canvas_height / self.image.height
                
                # Используем меньший масштаб
                self.zoom_level = min(scale_w, scale_h) * 0.9
                
                self.offset_x = 0
                self.offset_y = 0
                self.update_display()
                self.update_status("Fitted to screen")
    
    def zoom_in(self):
        self.zoom_level *= 1.2
        self.zoom_level = min(10.0, self.zoom_level)
        self.update_display()
    
    def zoom_out(self):
        self.zoom_level /= 1.2
        self.zoom_level = max(0.01, self.zoom_level)
        self.update_display()
    
    def move_image(self, dx, dy):
        self.offset_x += dx
        self.offset_y += dy
        self.update_display()
    
    def reset_view(self):
        self.zoom_level = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.crop_area = None
        self.crop_select_mode = False
        self.drawing_crop = False
        self.update_display()
        self.update_status("View reset")
    
    def set_crop_mode(self):
        if self.image:
            # Включаем режим выбора области
            self.crop_select_mode = True
            self.drawing_crop = False
            self.update_status("Click and drag to select crop area")
        else:
            messagebox.showwarning("Warning", "Please load an image first")
    
    def auto_crop_center(self):
        """Автоматическая обрезка по центру с правильным соотношением сторон"""
        if self.image:
            img_width, img_height = self.image.size
            target_ratio = 240 / 320  # 0.75
            
            if img_width / img_height > target_ratio:
                # Широкое изображение - обрезаем по бокам
                crop_height = img_height
                crop_width = int(crop_height * target_ratio)
            else:
                # Высокое изображение - обрезаем сверху/снизу
                crop_width = img_width
                crop_height = int(crop_width / target_ratio)
            
            # Центрируем
            x1 = (img_width - crop_width) // 2
            y1 = (img_height - crop_height) // 2
            x2 = x1 + crop_width
            y2 = y1 + crop_height
            
            self.crop_area = (x1, y1, x2, y2)
            self.update_display()
            self.update_info()
            self.update_status(f"Auto-crop area set: {crop_width}x{crop_height}")
        else:
            messagebox.showwarning("Warning", "Please load an image first")
    
    def crop_and_resize(self):
        if self.image and self.crop_area:
            try:
                x1, y1, x2, y2 = self.crop_area
                crop_width = x2 - x1
                crop_height = y2 - y1
                
                # Проверяем соотношение сторон
                current_ratio = crop_width / crop_height
                target_ratio = 240 / 320
                
                if abs(current_ratio - target_ratio) > 0.01:
                    response = messagebox.askyesno(
                        "Adjust Ratio",
                        f"Current crop ratio: {current_ratio:.3f}\n"
                        f"Target ratio (240x320): {target_ratio:.3f}\n"
                        "Adjust to target ratio before resizing?"
                    )
                    if response:
                        # Подгоняем область обрезки под нужное соотношение
                        if current_ratio > target_ratio:
                            # Слишком широко - уменьшаем ширину
                            new_width = int(crop_height * target_ratio)
                            center_x = (x1 + x2) // 2
                            x1 = center_x - new_width // 2
                            x2 = center_x + new_width // 2
                        else:
                            # Слишком узко - уменьшаем высоту
                            new_height = int(crop_width / target_ratio)
                            center_y = (y1 + y2) // 2
                            y1 = center_y - new_height // 2
                            y2 = center_y + new_height // 2
                        
                        # Обновляем область обрезки
                        self.crop_area = (x1, y1, x2, y2)
                        self.update_display()
                        self.update_info()
                
                # Обрезаем изображение
                cropped = self.image.crop(self.crop_area)
                
                # Масштабируем до целевого размера
                resized = cropped.resize(self.target_size, Image.Resampling.LANCZOS)
                
                # Сохраняем результат
                self.image = resized
                self.zoom_level = 1.0
                self.offset_x = 0
                self.offset_y = 0
                self.crop_area = None
                self.crop_select_mode = False
                
                self.update_display()
                self.update_info()
                self.update_status(f"Cropped and resized to {self.target_size[0]}x{self.target_size[1]}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Crop failed: {e}")
        else:
            messagebox.showwarning("Warning", "Please set crop area first")
    
    def send_to_esp32(self):
        if self.image and self.parent.connected:
            # Проверяем размер
            if self.image.size != self.target_size:
                response = messagebox.askyesno(
                    "Size Warning",
                    f"Image size is {self.image.size}, but target is {self.target_size}.\n"
                    "Do you want to resize it automatically?"
                )
                if response:
                    self.image = self.image.resize(self.target_size, Image.Resampling.LANCZOS)
                    self.update_display()
                    self.update_info()
                else:
                    return
            
            # Отправляем изображение
            def send_thread():
                try:
                    self.parent.log("Sending edited image...")
                    response = self.parent.send_command("IMAGE_RAW")
                    
                    if response and "READY_FOR_IMAGE" in response:
                        # Отправляем команду
                        self.parent.ser.write(b"SEND_IMAGE\n")
                        self.parent.ser.flush()
                        time.sleep(0.1)
                        
                        # Отправляем данные
                        self.parent.send_image_data(self.image)
                        
                        self.parent.log("✅ Edited image sent")
                    else:
                        self.parent.log("❌ ESP32 not ready for image")
                        
                except Exception as e:
                    self.parent.log(f"❌ Error sending image: {e}")
            
            threading.Thread(target=send_thread, daemon=True).start()
        else:
            if not self.parent.connected:
                messagebox.showerror("Error", "Not connected to ESP32")
            else:
                messagebox.showwarning("Warning", "No image to send")
    
    def save_image(self):
        if self.image:
            file_path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[("PNG files", "*.png"), ("JPEG files", "*.jpg"), ("All files", "*.*")]
            )
            
            if file_path:
                try:
                    self.image.save(file_path)
                    self.update_status(f"Image saved to {os.path.basename(file_path)}")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to save image: {e}")
        else:
            messagebox.showwarning("Warning", "No image to save")
    
    def update_info(self):
        """Обновляет информацию об изображении"""
        if self.image:
            info_text = f"Original: {self.original_image.width}x{self.original_image.height}\n"
            info_text += f"Current: {self.image.width}x{self.image.height}\n"
            info_text += f"Zoom: {self.zoom_level:.2f}x\n\n"
            
            if self.crop_area:
                x1, y1, x2, y2 = self.crop_area
                crop_w = x2 - x1
                crop_h = y2 - y1
                crop_ratio = crop_w / crop_h
                target_ratio = 240 / 320
                
                info_text += f"Crop Area:\n"
                info_text += f"  Size: {crop_w}x{crop_h}\n"
                info_text += f"  Ratio: {crop_ratio:.3f}\n"
                info_text += f"  Target: {target_ratio:.3f}\n"
                
                if abs(crop_ratio - target_ratio) > 0.01:
                    info_text += "  ⚠️ Ratio mismatch!\n"
                else:
                    info_text += "  ✓ Ratio OK\n"
            
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(1.0, info_text)
    
    def update_status(self, message):
        self.status_label.config(text=message)


class ESP32FastGifUploader:
    def __init__(self, port='COM3'):
        self.port = port
        self.ser = None
        self.connected = False
        self.stop_gif = False
        self.gif_active = False
        
        # Создаем GUI
        self.root = tk.Tk()
        self.root.title("ESP32 Fast GIF Uploader")
        self.root.geometry("600x700")
        
        self.setup_gui()
        
    def setup_gui(self):
        # Панель подключения
        conn_frame = tk.Frame(self.root)
        conn_frame.pack(pady=10)
        
        tk.Label(conn_frame, text="COM Port:").pack(side=tk.LEFT)
        self.port_var = tk.StringVar(value=self.port)
        tk.Entry(conn_frame, textvariable=self.port_var, width=10).pack(side=tk.LEFT, padx=5)
        
        self.connect_btn = tk.Button(conn_frame, text="Connect", 
                                    command=self.toggle_connection)
        self.connect_btn.pack(side=tk.LEFT)
        
        # Кнопка редактора
        self.editor_btn = tk.Button(conn_frame, text="🖼️ Editor",
                                   command=self.open_editor,
                                   state=tk.DISABLED)
        self.editor_btn.pack(side=tk.LEFT, padx=10)
        
        # Статус
        self.status_label = tk.Label(self.root, text="Disconnected", fg="red")
        self.status_label.pack()
        
        # Панель поворота
        rot_frame = tk.Frame(self.root)
        rot_frame.pack(pady=10)
        
        tk.Label(rot_frame, text="Rotation:").pack(side=tk.LEFT)
        self.rotation_var = tk.IntVar(value=3)
        
        for text, value in [("0°", 0), ("90°", 1), ("180°", 2), ("270°", 3)]:
            tk.Radiobutton(rot_frame, text=text, variable=self.rotation_var, 
                          value=value, command=self.change_rotation).pack(side=tk.LEFT, padx=2)
        
        # Кнопки управления
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=10)
        
        tk.Button(control_frame, text="Clear", 
                 command=self.clear_screen, width=10).pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="Test", 
                 command=self.quick_test, width=10).pack(side=tk.LEFT, padx=5)
        
        # Загрузка изображений
        upload_frame = tk.Frame(self.root)
        upload_frame.pack(pady=15)
        
        tk.Label(upload_frame, text="Upload", font=("Arial", 12, "bold")).pack()
        
        btn_frame = tk.Frame(upload_frame)
        btn_frame.pack(pady=10)
        
        self.image_btn = tk.Button(btn_frame, text="📷 Image", 
                                  command=self.select_image, 
                                  state=tk.DISABLED, width=12)
        self.image_btn.pack(side=tk.LEFT, padx=5)
        
        self.gif_btn = tk.Button(btn_frame, text="🎬 GIF (Fast)", 
                                command=self.select_gif, 
                                state=tk.DISABLED, width=12)
        self.gif_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = tk.Button(btn_frame, text="⏹️ Stop", 
                                 command=self.stop_animation,
                                 state=tk.DISABLED, width=12)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # Настройки GIF
        settings_frame = tk.Frame(self.root)
        settings_frame.pack(pady=10)
        
        tk.Label(settings_frame, text="FPS:").pack(side=tk.LEFT)
        self.fps_var = tk.IntVar(value=10)
        tk.Spinbox(settings_frame, from_=1, to=30, 
                  textvariable=self.fps_var, width=4).pack(side=tk.LEFT, padx=5)
        
        tk.Label(settings_frame, text="Loops:").pack(side=tk.LEFT, padx=(10,0))
        self.loops_var = tk.IntVar(value=0)
        tk.Spinbox(settings_frame, from_=0, to=100, 
                  textvariable=self.loops_var, width=4).pack(side=tk.LEFT)
        
        # Информация
        self.info_label = tk.Label(self.root, text="", fg="blue")
        self.info_label.pack()
        
        # Прогресс
        self.progress = ttk.Progressbar(self.root, length=400, mode='determinate')
        self.progress.pack(pady=10)
        
        self.progress_label = tk.Label(self.root, text="")
        self.progress_label.pack()
        
        # Лог
        self.log_text = tk.Text(self.root, height=10, width=60)
        self.log_text.pack(pady=10)
        
        scrollbar = tk.Scrollbar(self.root, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
    
    def open_editor(self):
        """Открыть редактор изображений"""
        editor = ImageEditor(self)
    
    def log(self, message):
        """Добавить сообщение в лог"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update()
    
    def toggle_connection(self):
        if not self.connected:
            self.connect()
        else:
            self.disconnect()

    def connect(self):
        try:
            self.port = self.port_var.get()
            # Пробуем подключиться с разными скоростями
            speeds = [2000000, 115200, 921600, 460800]
            
            for speed in speeds:
                try:
                    self.log(f"Trying {speed} baud...")
                    self.ser = serial.Serial(self.port, speed, timeout=1)
                    time.sleep(2)
                    
                    # Очищаем буфер ввода
                    self.ser.reset_input_buffer()
                    
                    # Сразу очищаем экран на ESP32
                    self.ser.write(b"CLEAR\n")
                    self.ser.flush()
                    time.sleep(0.2)
                    
                    # Читаем начальные сообщения
                    initial_messages = []
                    start_time = time.time()
                    while time.time() - start_time < 1.0:  # Читаем 1 секунду
                        if self.ser.in_waiting:
                            line = self.ser.readline().decode(errors='ignore').strip()
                            if line:
                                initial_messages.append(line)
                                self.log(f"ESP32: {line}")
                        else:
                            time.sleep(0.01)
                    
                    self.connected = True
                    self.log(f"✅ Connected at {speed} baud")
                    
                    # Еще раз очищаем экран для гарантии
                    self.send_command("CLEAR")
                    
                    break
                    
                except Exception as e:
                    self.log(f"Failed at {speed} baud: {e}")
                    if self.ser:
                        self.ser.close()
                    continue
            
            if not self.connected:
                raise Exception("Failed to connect at any baud rate")
            
            self.connect_btn.config(text="Disconnect")
            self.image_btn.config(state=tk.NORMAL)
            self.gif_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.NORMAL)
            self.editor_btn.config(state=tk.NORMAL)
            self.status_label.config(text=f"Connected to {self.port}", fg="green")
            
            # Восстанавливаем поворот экрана
            self.change_rotation()
            
            # Получаем справку по командам
            self.send_command("HELP")
            
            # Финальная очистка экрана
            time.sleep(0.2)
            self.send_command("CLEAR")
            
            self.log("✅ Ready to use")
            
        except Exception as e:
            self.log(f"❌ Connection error: {e}")
            # Пробуем закрыть порт если что-то пошло не так
            if self.ser:
                try:
                    self.ser.close()
                except:
                    pass
                self.ser = None

    def disconnect(self):
        # Сначала останавливаем анимацию если она активна
        self.stop_animation()
        
        if self.connected and self.ser:
            try:
                # Очищаем экран перед отключением
                self.log("Clearing screen before disconnect...")
                self.send_command("CLEAR", wait_response=False)
                time.sleep(0.3)
            except:
                pass
            
            try:
                self.ser.close()
                self.log("Port closed")
            except Exception as e:
                self.log(f"Error closing port: {e}")
        
        self.connected = False
        self.connect_btn.config(text="Connect")
        self.image_btn.config(state=tk.DISABLED)
        self.gif_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.DISABLED)
        self.editor_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Disconnected", fg="red")
        self.log("🔌 Disconnected")
    
    def change_rotation(self):
        if self.connected:
            rotation = self.rotation_var.get()
            self.send_command(f"ROTATION {rotation}")
            self.log(f"Rotation: {rotation}")
    
    def send_command(self, cmd, wait_response=True):
        if not self.connected:
            return None
        
        try:
            self.ser.write((cmd + '\n').encode())
            self.ser.flush()
            
            if wait_response:
                time.sleep(0.1)
                response = ""
                while self.ser.in_waiting:
                    line = self.ser.readline().decode().strip()
                    if line:
                        response = line
                return response
            return None
        except Exception as e:
            self.log(f"Error: {e}")
            return None
    
    def clear_screen(self):
        if self.connected:
            self.send_command("CLEAR")
            self.log("Screen cleared")
    
    def quick_test(self):
        if self.connected:
            self.log("Running test...")
            self.send_command("TEST")
    
    def select_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp")]
        )
        
        if file_path:
            self.log(f"Image: {os.path.basename(file_path)}")
            threading.Thread(target=self.send_image, args=(file_path,), daemon=True).start()
    
    def select_gif(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("GIF files", "*.gif")]
        )
        
        if file_path:
            self.log(f"GIF: {os.path.basename(file_path)}")
            threading.Thread(target=self.send_fast_gif, args=(file_path,), daemon=True).start()
    
    def stop_animation(self):
        if not self.gif_active:
            return
            
        self.stop_gif = True
        
        if self.connected and self.gif_active:
            try:
                self.log("Stopping animation...")
                
                # Отправляем команду остановки
                self.send_command("GIF_STOP", wait_response=False)
                time.sleep(0.1)
                
                # Очищаем буфер ввода
                self.ser.reset_input_buffer()
                
                # Даем время на обработку
                time.sleep(0.5)
                
                # Проверяем, что порт все еще отвечает
                try:
                    response = self.send_command("CLEAR", wait_response=True)
                    if response == "OK":
                        self.log("✅ Animation stopped and port responsive")
                    else:
                        self.log("⚠️ Port responded but with unexpected message")
                except:
                    self.log("⚠️ Port not responding, trying to reconnect...")
                    self.reconnect_port()
                
            except Exception as e:
                self.log(f"❌ Stop error: {e}")
                self.reconnect_port()
        
        self.stop_gif = False
        self.gif_active = False
    
    def reconnect_port(self):
        """Переподключиться к порту"""
        if not self.connected:
            return False
            
        try:
            # Закрываем порт
            if self.ser:
                self.ser.close()
            time.sleep(1)
            
            # Пробуем переподключиться
            self.log("Reconnecting to port...")
            
            for speed in [2000000, 115200, 921600, 460800]:
                try:
                    self.ser = serial.Serial(self.port, speed, timeout=1)
                    time.sleep(2)
                    
                    # Очищаем буфер
                    while self.ser.in_waiting:
                        self.ser.readline()
                    
                    self.log(f"✅ Reconnected at {speed} baud")
                    
                    # Проверяем работу
                    response = self.send_command("CLEAR")
                    if response == "OK":
                        return True
                        
                except Exception as e:
                    continue
            
            # Если не удалось переподключиться
            self.log("❌ Could not reconnect automatically")
            self.disconnect()
            return False
            
        except Exception as e:
            self.log(f"❌ Reconnection error: {e}")
            return False
    
    def send_image(self, image_path):
        try:
            img = Image.open(image_path)
            img = img.resize((240, 320))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            self.log("Sending image...")
            response = self.send_command("IMAGE_RAW")
            
            if response and "READY_FOR_IMAGE" in response:
                # Отправляем команду
                self.ser.write(b"SEND_IMAGE\n")
                self.ser.flush()
                time.sleep(0.1)
                
                # Отправляем данные
                self.send_image_data(img)
                
                self.log("✅ Image sent")
            
        except Exception as e:
            self.log(f"Error: {e}")
    
    def send_fast_gif(self, gif_path):
        try:
            self.stop_gif = False
            self.gif_active = True
            
            gif = Image.open(gif_path)
            frames = []
            
            # Извлекаем кадры
            for frame in ImageSequence.Iterator(gif):
                frames.append(frame.copy())
            
            total_frames = len(frames)
            self.log(f"GIF frames: {total_frames}")
            
            # Оптимизация: ограничиваем количество кадров
            max_frames = 30
            if total_frames > max_frames:
                step = total_frames // max_frames
                frames = frames[::step][:max_frames]
                self.log(f"Optimized to {len(frames)} frames")
            
            fps = self.fps_var.get()
            frame_delay = 1.0 / fps
            loops = self.loops_var.get()
            
            # Запускаем быстрый режим
            self.log("Starting fast GIF mode...")
            response = self.send_command("GIF_FAST")
            
            if response and "GIF_FAST_READY" in response:
                self.log("ESP32 ready for fast GIF")
                
                # Подготавливаем кадры
                prepared_frames = []
                for frame in frames:
                    frame_resized = frame.resize((240, 320))
                    if frame_resized.mode != 'RGB':
                        frame_resized = frame_resized.convert('RGB')
                    prepared_frames.append(frame_resized)
                
                loop_count = 0
                frame_count = 0
                start_time = time.time()
                
                while (loops == 0 or loop_count < loops) and not self.stop_gif:
                    for img in prepared_frames:
                        if self.stop_gif:
                            break
                        
                        frame_start = time.time()
                        
                        # Отправляем кадр
                        success = self.send_gif_frame_fast(img)
                        
                        if success:
                            frame_count += 1
                            
                            # Обновляем информацию каждые 10 кадров
                            if frame_count % 10 == 0:
                                elapsed = time.time() - start_time
                                current_fps = frame_count / elapsed
                                self.info_label.config(text=f"FPS: {current_fps:.1f}")
                                self.root.update()
                        
                        # Задержка для поддержания FPS
                        process_time = time.time() - frame_start
                        sleep_time = max(0, frame_delay - process_time)
                        time.sleep(sleep_time)
                    
                    loop_count += 1
                    if loops > 0:
                        self.log(f"Loop {loop_count}/{loops}")
                
                # Завершаем
                if not self.stop_gif:
                    self.send_command("GIF_STOP", False)
                
                # Статистика
                total_time = time.time() - start_time
                avg_fps = frame_count / total_time if total_time > 0 else 0
                self.log(f"✅ GIF complete: {frame_count} frames, {avg_fps:.1f} avg FPS")
                
            else:
                self.log("❌ Fast mode not available")
            
            self.stop_gif = False
            self.gif_active = False
            
        except Exception as e:
            self.log(f"❌ GIF error: {e}")
            self.stop_gif = False
            self.gif_active = False
    
    def send_image_data(self, img):
        """Отправить данные изображения построчно"""
        for y in range(320):
            row_data = bytearray()
            for x in range(240):
                r, g, b = img.getpixel((x, y))
                rgb565 = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
                row_data.extend(rgb565.to_bytes(2, 'little'))
            
            self.ser.write(row_data)
            
            # Прогресс
            if y % 64 == 0:
                progress = (y / 320) * 100
                self.progress['value'] = progress
                self.progress_label.config(text=f"{progress:.1f}%")
                self.root.update()
        
        self.progress['value'] = 100
        self.progress_label.config(text="100%")
    
    def send_gif_frame_fast(self, img):
        """Быстрая отправка кадра GIF"""
        try:
            # Отправляем команду
            self.ser.write(b"SEND_FRAME\n")
            self.ser.flush()
            
            # Отправляем данные построчно БЕЗ задержек
            for y in range(320):
                row_data = bytearray()
                for x in range(240):
                    r, g, b = img.getpixel((x, y))
                    rgb565 = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
                    row_data.extend(rgb565.to_bytes(2, 'little'))
                
                self.ser.write(row_data)
            
            self.ser.flush()
            
            # Ждем ответ (но не долго)
            start_time = time.time()
            while time.time() - start_time < 0.1:  # Увеличил таймаут до 100ms
                if self.ser.in_waiting:
                    line = self.ser.readline().decode().strip()
                    if "FRAME_OK" in line:
                        # Можно извлечь время отрисовки кадра
                        parts = line.split()
                        if len(parts) > 1:
                            frame_time = parts[1]
                        return True
            
            return False
            
        except Exception as e:
            self.log(f"Frame error: {e}")
            return False
    
    def run(self):
        self.root.mainloop()

def main():
    print("="*50)
    print("ESP32 Fast GIF Uploader with Image Editor")
    print("="*50)
    
    app = ESP32FastGifUploader()
    app.run()

if __name__ == "__main__":
    main()