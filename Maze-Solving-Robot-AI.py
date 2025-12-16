import pygame
import tkinter as tk
from tkinter import ttk
import random
import time
import os
from queue import PriorityQueue, Queue
from collections import deque
import threading

# إعدادات الشبكة
GRID_SIZE = 20
CELL_SIZE = 30
WINDOW_WIDTH = GRID_SIZE * CELL_SIZE
WINDOW_HEIGHT = GRID_SIZE * CELL_SIZE

# الألوان المحدثة
COLORS = {
    "background": "#1e1e2f",  # خلفية داكنة
    "grid": "#2d2d44",  # شبكة بلون داكن
    "robot": "#4caf50",  # روبوت بلون أخضر
    "target": "#ff5252",  # هدف بلون أحمر
    "path": "#2196f3",  # مسار بلون أزرق
    "wall": "#444444",  # جدران بلون رمادي داكن
    "trail": "#9c27b0",  # أثر بلون بنفسجي
}

class MazeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("برنامج استكشاف المتاهة")

        # تعريف نوع الخوارزمية
        self.algorithm_type = tk.StringVar(value="A*")
        self.speed = tk.DoubleVar(value=0.2)  # تعريف سرعة الحركة

        # إعداد النافذة
        self.root.geometry("1920x1080")
        self.style = ttk.Style()
        self.style.configure("TButton", font=("Roboto", 12), padding=10, relief="raised", background="#4caf50", foreground="white")
        self.style.map("TButton", background=[("active", "#45a049")])  # تغيير اللون عند النقر
        self.style.configure("TLabel", font=("Roboto", 12), background=COLORS["background"], foreground="white")
        self.style.configure("TCombobox", font=("Roboto", 12))
        self.style.configure("Horizontal.TScale", background=COLORS["background"])

        # إطار النافذة الرئيسية
        self.main_frame = ttk.Frame(root, padding="20", style="Main.TFrame")
        self.main_frame.grid(row=0, column=0, sticky="nsew")

        # إضافة الأزرار والواجهة
        self.create_widgets()

        # إعداد Pygame
        self.pygame_frame = ttk.Frame(self.main_frame, width=WINDOW_WIDTH, height=WINDOW_HEIGHT)
        self.pygame_frame.grid(row=1, column=0, columnspan=7, pady=10)
        self.pygame_canvas = tk.Canvas(self.pygame_frame, width=WINDOW_WIDTH, height=WINDOW_HEIGHT)
        self.pygame_canvas.pack()

        os.environ['SDL_WINDOWID'] = str(self.pygame_canvas.winfo_id())
        pygame.init()
        pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.screen = pygame.display.get_surface()

        # إعداد الشبكة
        self.grid = self.generate_grid()
        self.robot_position = (0, 0)
        self.target_position = self.generate_random_position()
        self.trail = []
        self.is_running = False

        # رسم الشبكة
        self.draw_grid()

        # بدء حلقة Pygame
        threading.Thread(target=self.run_pygame_loop, daemon=True).start()

    def create_widgets(self):
        """إضافة الأزرار والواجهة"""
        ttk.Button(self.main_frame, text="بدء الخوارزمية", command=self.start_algorithm, style="TButton").grid(row=0, column=0, padx=10, pady=10)
        ttk.Button(self.main_frame, text="إعادة تعيين", command=self.reset_maze, style="TButton").grid(row=0, column=1, padx=10, pady=10)
        ttk.Button(self.main_frame, text="خروج", command=self.root.quit, style="TButton").grid(row=0, column=2, padx=10, pady=10)

        # قائمة اختيار نوع الخوارزمية
        ttk.Label(self.main_frame, text="اختر الخوارزمية:", style="TLabel").grid(row=0, column=3, padx=10, pady=10)
        ttk.Combobox(self.main_frame, textvariable=self.algorithm_type, values=["A*", "Greedy", "Dijkstra", "BFS", "DFS"], style="TCombobox").grid(row=0, column=4, padx=10, pady=10)

        # قائمة اختيار السرعة
        ttk.Label(self.main_frame, text="اختر السرعة:", style="TLabel").grid(row=0, column=5, padx=10, pady=10)
        ttk.Scale(self.main_frame, from_=0.1, to=1.0, variable=self.speed, orient=tk.HORIZONTAL, style="Horizontal.TScale").grid(row=0, column=6, padx=10, pady=10)

    def generate_grid(self):
        """إنشاء شبكة تحتوي على جدران عشوائية"""
        grid = [[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        for _ in range(GRID_SIZE * 2):
            x, y = random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1)
            grid[x][y] = 1  # الجدران
        return grid

    def generate_random_position(self):
        """توليد موقع عشوائي غير مسدود"""
        while True:
            x, y = random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1)
            if self.grid[x][y] == 0:
                return (x, y)

    def draw_grid(self):
        """رسم الشبكة"""
        self.screen.fill(pygame.Color(COLORS["background"]))
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                color = COLORS["grid"]
                if (row, col) == self.robot_position:
                    color = COLORS["robot"]
                elif (row, col) == self.target_position:
                    color = COLORS["target"]
                elif self.grid[row][col] == 1:
                    color = COLORS["wall"]
                pygame.draw.rect(
                    self.screen,
                    pygame.Color(color),
                    (col * CELL_SIZE, row * CELL_SIZE, CELL_SIZE - 1, CELL_SIZE - 1),
                )

        # رسم المسار البنفسجي
        for i in range(len(self.trail) - 1):
            start = self.get_center(self.trail[i])
            end = self.get_center(self.trail[i + 1])
            pygame.draw.line(self.screen, pygame.Color(COLORS["trail"]), start, end, 3)

        pygame.display.flip()

    def get_center(self, position):
        """إرجاع مركز الخلية"""
        row, col = position
        x = col * CELL_SIZE + CELL_SIZE // 2
        y = row * CELL_SIZE + CELL_SIZE // 2
        return (x, y)

    def heuristic(self, a, b):
        """حساب مانهاتن هيرستك"""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def a_star_algorithm(self, start, goal):
        """تنفيذ خوارزمية A*"""
        open_set = PriorityQueue()
        open_set.put((0, start))
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self.heuristic(start, goal)}

        while not open_set.empty():
            _, current = open_set.get()

            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path

            row, col = current
            neighbors = [
                (row + 1, col), (row - 1, col),
                (row, col + 1), (row, col - 1)
            ]

            for neighbor in neighbors:
                n_row, n_col = neighbor
                if 0 <= n_row < GRID_SIZE and 0 <= n_col < GRID_SIZE and self.grid[n_row][n_col] == 0:
                    temp_g_score = g_score[current] + 1
                    if neighbor not in g_score or temp_g_score < g_score[neighbor]:
                        came_from[neighbor] = current
                        g_score[neighbor] = temp_g_score
                        f_score[neighbor] = temp_g_score + self.heuristic(neighbor, goal)
                        open_set.put((f_score[neighbor], neighbor))

        return []

    def greedy_algorithm(self, start, goal):
        """تنفيذ خوارزمية Greedy"""
        open_set = PriorityQueue()
        open_set.put((self.heuristic(start, goal), start))
        came_from = {}

        while not open_set.empty():
            _, current = open_set.get()

            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path

            row, col = current
            neighbors = [
                (row + 1, col), (row - 1, col),
                (row, col + 1), (row, col - 1)
            ]

            for neighbor in neighbors:
                n_row, n_col = neighbor
                if 0 <= n_row < GRID_SIZE and 0 <= n_col < GRID_SIZE and self.grid[n_row][n_col] == 0:
                    if neighbor not in came_from:
                        came_from[neighbor] = current
                        open_set.put((self.heuristic(neighbor, goal), neighbor))

        return []

    def bfs_algorithm(self, start, goal):
        """تنفيذ خوارزمية BFS"""
        queue = Queue()
        queue.put(start)
        came_from = {}
        visited = set()

        while not queue.empty():
            current = queue.get()

            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path

            row, col = current
            neighbors = [
                (row + 1, col), (row - 1, col),
                (row, col + 1), (row, col - 1)
            ]

            for neighbor in neighbors:
                if neighbor not in visited and 0 <= neighbor[0] < GRID_SIZE and 0 <= neighbor[1] < GRID_SIZE and self.grid[neighbor[0]][neighbor[1]] == 0:
                    visited.add(neighbor)
                    came_from[neighbor] = current
                    queue.put(neighbor)

        return []

    def dfs_algorithm(self, start, goal):
        """تنفيذ خوارزمية DFS"""
        stack = deque([start])
        came_from = {}
        visited = set()

        while stack:
            current = stack.pop()

            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path

            row, col = current
            neighbors = [
                (row + 1, col), (row - 1, col),
                (row, col + 1), (row - 1, col)
            ]

            for neighbor in neighbors:
                if neighbor not in visited and 0 <= neighbor[0] < GRID_SIZE and 0 <= neighbor[1] < GRID_SIZE and self.grid[neighbor[0]][neighbor[1]] == 0:
                    visited.add(neighbor)
                    came_from[neighbor] = current
                    stack.append(neighbor)

        return []

    def dijkstra_algorithm(self, start, goal):
        """تنفيذ خوارزمية Dijkstra"""
        open_set = PriorityQueue()
        open_set.put((0, start))
        came_from = {}
        cost_so_far = {start: 0}

        while not open_set.empty():
            _, current = open_set.get()

            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path

            row, col = current
            neighbors = [
                (row + 1, col), (row - 1, col),
                (row, col + 1), (row, col - 1)
            ]

            for neighbor in neighbors:
                n_row, n_col = neighbor
                if 0 <= n_row < GRID_SIZE and 0 <= n_col < GRID_SIZE and self.grid[n_row][n_col] == 0:
                    new_cost = cost_so_far[current] + 1
                    if neighbor not in cost_so_far or new_cost < cost_so_far[neighbor]:
                        cost_so_far[neighbor] = new_cost
                        priority = new_cost
                        open_set.put((priority, neighbor))
                        came_from[neighbor] = current

        return []

    def start_algorithm(self):
        """بدء الخوارزمية"""
        if self.is_running:
            return
        self.is_running = True
        algorithm = self.algorithm_type.get()
        if algorithm == "A*":
            path = self.a_star_algorithm(self.robot_position, self.target_position)
        elif algorithm == "Greedy":
            path = self.greedy_algorithm(self.robot_position, self.target_position)
        elif algorithm == "Dijkstra":
            path = self.dijkstra_algorithm(self.robot_position, self.target_position)
        elif algorithm == "BFS":
            path = self.bfs_algorithm(self.robot_position, self.target_position)
        elif algorithm == "DFS":
            path = self.dfs_algorithm(self.robot_position, self.target_position)
        else:
            print("خوارزمية غير معروفة")
            return

        if not path:
            print("لا يوجد مسار")
            return

        def move_robot():
            for position in path:
                if not self.is_running:
                    break
                self.trail.append(self.robot_position)
                self.robot_position = position
                self.draw_grid()
                time.sleep(self.speed.get())

        threading.Thread(target=move_robot).start()

    def reset_maze(self):
        """إعادة التعيين"""
        self.is_running = False
        self.grid = self.generate_grid()
        self.robot_position = (0, 0)
        self.target_position = self.generate_random_position()
        self.trail = []
        self.draw_grid()

    def run_pygame_loop(self):
        """تشغيل حلقة Pygame"""
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    self.root.quit()
                    return
            self.draw_grid()
            pygame.display.flip()
            time.sleep(0.1)

if __name__ == "__main__":
    root = tk.Tk()
    app = MazeApp(root)
    root.mainloop()