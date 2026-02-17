# Author: Oleksandr Teteria
# v1.0.4
# 17.02.2026
# Implemented and tested on Pi Pico with RP2040
# Released under the MIT license

import machine, neopixel, time, random
from np_utils import *
from collections import deque #двобічна черга, додавання елемента в початок за O(1)


green = 0, 1, 0
red = 40, 0, 0
blue = 0, 0, 60
magenta = 30, 0, 30
yellow = 30, 20, 0
teal = 0, 5, 3
nothing = 0, 0, 0

n = 16 # number of row
m = 16 # number of col
end_dot_pause = 20 # затримка в мсек після "поїдання" точки
restart_pause = 1000 # затримка перед перезапуском
len_snake = 2 # початкова довжина змії
snk_color = blue # колір змії
bg_color = green # колір фону
n_cross = 12 # максимальна кількість точок перетину змії самої себе при пересуванні, після чого вона зникає
n_dot = 11   # кількість точок
dot_color = red # колір точок
# # номер прямокутника з координат якого випадково буде вибиратись положення точок,
# якщо None - то з усієї матриці
dot_rect = 3 

# швидкість точок
#SPEED_PATTERN = (1, )
SPEED_PATTERN = (1, 0)          # раз через раз
#SPEED_PATTERN = (1, 0, 0)     # рух 1 раз на 3
#SPEED_PATTERN = (1, 0, 0, 0)  # рух 1 раз на 4

top_border = [(-1, j) for j in range(m)]
low_border = [(n, j) for j in range(m)]
l_border = [(i, -1) for i in range(n)]
r_border = [(i, m) for i in range(n)]
border = top_border + low_border + l_border + r_border

np = make_np(20, n, m)
# кнопка виходу з програми
exit_pin = make_exit_pin(15)

class Matrix():
    
    def border(self, i, j):
        return i == -1 or i == n or j == -1 or j == m
    
    def __init__(self, color=nothing):
        self.color = color # колір фону
        self.matrix = [[self.color for j in range(m)] for i in range(n)] # матриця фону
        # координати межі
        self.l_ban = {(i, j)
              for j in range(-1, m+1)
              for i in range(-1, n+1)
              if self.border(i, j)}
        # координати матриці
        self.koord = [(i,j) for j in range(m) for i in range(n)]
        
    def pos_allowd(self, i, j):
        '''
        Вертає True, якщо передані координати не попадають на межу матриці,
        інакше False
        '''
        return 0 <= i < n and 0 <= j < m 

    def l_dot(self, dot_color):
        '''Вертає список з координатами точок, колір яких співпадає з dot_color
        '''
        return [(i,j) for j in range(m) for i in range(n)
                if dot_color == self.matrix[i][j]]
        
class Dot():
    def __init__(self, matrix, color, rect=None):
        self.matrix = matrix      # примірник класу Matrix
        self.color = color        # колір точки
        self.rect = rect          # список координат з яких буде вибиратись позиція точки, якщо None, то вибирається з усієї матриці
        self.pos = self.gen_dot() # позиція точки (координати i, j)
        self.dot_out = False # True, якщо координати точки на межі матриці

    def gen_dot(self):
        # формує точку з випадковими координатами в межах координат matrix, або із списка rect
        if self.rect is None:
            choice_xy = random.choice(self.matrix.koord)
        else:
            choice_xy = random.choice(self.rect)
        self.matrix.matrix[choice_xy[0]][choice_xy[1]] = self.color
        return choice_xy
    
    def move_dot(self, direction):
        # пересуває точку в напрямку direction ('up','down','l','r')
        def move_r():
            l[1] += 1
            
        def move_l():
            l[1] -= 1

        def move_up():
            l[0] -= 1
        
        def move_down():
            l[0] += 1

        d_move = {'up':move_up, 'down':move_down, 'l':move_l, 'r':move_r}
        if not self.dot_out:
            self.matrix.matrix[self.pos[0]][self.pos[1]] = self.matrix.color
        l = list(self.pos)
        d_move[direction]()
        self.pos = tuple(l)
        self.dot_out = True if self.pos in self.matrix.l_ban else False
        if not self.dot_out:
           self.matrix.matrix[self.pos[0]][self.pos[1]] = self.color
    
class Snake():
    
    def __init__(self, matrix, pos, length):
        self.matrix = matrix   # масив-список з елементів (r, g, b), що визначає матрицю n x m
        self.pos = pos         # початкова позиція голови змії (координати i, j), повинна лежати в координатах межі matrix
        self.length = length   # довжина змії

        # черга, що визначає поточне положення змії, спочатку генерується функцією gen_pos_first()
        self.pos_snake = deque(self.gen_pos_first(), m * n)
        
        self.last_move = ''
        self.head = self.pos_snake[0]
        self._seen = set()   # для самоперетинів 
        
    def gen_pos_first(self):
        if self.pos in top_border:
            self.pos_snake = [(-1-i, self.pos[1]) for i in range(self.length)]
        elif self.pos in low_border:
            self.pos_snake = [(n+i, self.pos[1]) for i in range(self.length)]
        elif self.pos in l_border:
            self.pos_snake = [(self.pos[0], -1-j) for j in range(self.length)]
        elif self.pos in r_border:
            self.pos_snake = [(self.pos[0], m+j) for j in range(self.length)]        
        else:
            return print('invalid first position for snake!')
        return self.pos_snake

    def move_r(self, pop_true):
        # якщо pop_true, то довжина змії не зростає, забирається останній елемент в списку координат
        i = self.pos_snake[0][0]
        j = self.pos_snake[0][1]
        self.pos_snake.appendleft((i, j+1))
        if pop_true:
            self.pos_snake.pop()
        self.last_move = 'r'
    
    def move_l(self, pop_true):
        i = self.pos_snake[0][0]
        j = self.pos_snake[0][1]
        self.pos_snake.appendleft((i, j-1))
        if pop_true:
            self.pos_snake.pop()
        self.last_move = 'l'
    
    def move_up(self, pop_true):
        i = self.pos_snake[0][0]
        j = self.pos_snake[0][1]
        self.pos_snake.appendleft((i-1, j))
        if pop_true:
            self.pos_snake.pop()
        self.last_move = 'up'
    
    def move_down(self, pop_true):
        i = self.pos_snake[0][0]
        j = self.pos_snake[0][1]
        self.pos_snake.appendleft((i+1, j))
        if pop_true:
            self.pos_snake.pop()
        self.last_move = 'down'

    def set_snake(self, color, reduce=False, mat=None):
        if mat is None:
            mat = self.matrix.matrix
        pos_allowd = self.matrix.pos_allowd
        ps = self.pos_snake

        # швидкий шлях без градієнта
        if not reduce:
            for (i, j) in ps:
                if pos_allowd(i, j):
                    mat[i][j] = color
            hi, hj = ps[0]
            if pos_allowd(hi, hj):
                mat[hi][hj] = yellow
            return

        L = len(ps)

        r, g, b = color
        dr = (r + (L // 2)) // L
        dg = (g + (L // 2)) // L
        db = (b + (L // 2)) // L

        # якщо все нулі — мінімальна деградація
        if (dr | dg | db) == 0:
            dr = dg = db = 1

        seen = self._seen
        seen.clear()
        seen_add = seen.add

        tr, tg, tb = r, g, b

        for (i, j) in ps:
            if pos_allowd(i, j) and (i, j) not in seen:
                mat[i][j] = (tr, tg, tb)
                seen_add((i, j))

            # temp_color = max(temp_color - delta, temp_color) по компонентам
            if tr > dr: tr -= dr
            if tg > dg: tg -= dg
            if tb > db: tb -= db

        # голова
        hi, hj = ps[0]
        if pos_allowd(hi, hj):
            mat[hi][hj] = yellow


def frame_clear(frame, color):
    for i in range(n):
        row = frame[i]
        for j in range(m):
            row[j] = color

def render_frame(frame, d_dot, snk, snake_color):
    # 1) фон
    frame_clear(frame, bg_color)

    # 2) точки
    for dot in d_dot.values():
        if not dot.dot_out:
            i, j = dot.pos
            if 0 <= i < n and 0 <= j < m:
                frame[i][j] = dot_color

    # 3) змія поверх точок
    snk.set_snake(snake_color, True, frame)

    # 4) вивід
    np_write_matrix(np, frame, n, m)
    

def init_snake(bg, d_dot, frame):
    first_pos = random.choice(border)
    snk = Snake(bg, first_pos, len_snake)
    len_inc = False

    def move_first(pop_true):
        if first_pos in top_border:
            snk.move_down(pop_true)
        elif first_pos in low_border:
            snk.move_up(pop_true)
        elif first_pos in l_border:
            snk.move_r(pop_true)
        else:
            snk.move_l(pop_true)

    for _ in range(n // 2):
        # pop_true=True -> не росте; False -> росте
        move_first(pop_true=not len_inc)

        # чи стала голова на точку (якщо так — “з’їли” її, щоб не бігала невидима)
        head = snk.pos_snake[0]
        eaten_key = None
        for k, d in d_dot.items():
            if (not d.dot_out) and (d.pos == head):
                eaten_key = k
                break
        len_inc = (eaten_key is not None)
        if eaten_key is not None:
            del d_dot[eaten_key]

        render_frame(frame, d_dot, snk, snk_color)
        time.sleep_ms(end_dot_pause)

    return snk, bg, d_dot, len_inc


def move_snake(snk, dot, last_move, len_inc, bg, d_dot, frame):
    if last_move == 'y':
        if snk.pos_snake[0][0] < dot.pos[0]:
            snk.move_down(not len_inc)
        elif snk.pos_snake[0][0] > dot.pos[0]:
            snk.move_up(not len_inc)
        last_move = 'x'
    elif last_move == 'x':
        if snk.pos_snake[0][1] < dot.pos[1]:
            snk.move_r(not len_inc)
        elif snk.pos_snake[0][1] > dot.pos[1]:
            snk.move_l(not len_inc)
        last_move = 'y'

    len_inc = (snk.pos_snake[0] == dot.pos)

    render_frame(frame, d_dot, snk, snk_color)
    time.sleep_ms(end_dot_pause)

    return snk, last_move, len_inc, bg


def dot_move_direction2(snk, dot, axis_y):
    # axis_y=True  -> рух по Y (up/down)
    # axis_y=False -> рух по X (l/r)
    if axis_y:
        return 'down' if snk.pos_snake[0][0] < dot.pos[0] else 'up'
    else:
        return 'r' if snk.pos_snake[0][1] < dot.pos[1] else 'l'


def min_distance(t, dots):
    '''
     t - кортеж координат (i, j)
     dots: dict {key: Dot}
     вертає ключ словника dots, де значення - точка
     з найменшою відстанню до координат t
    '''
    dist = (((t[0] - dots[key].pos[0])**2 + (t[1] - dots[key].pos[1])**2, key)
            for key in dots)
    return min(dist)[1]


def main_loop(koord):
    speed_idx = 0   # фаза швидкості
    axis_phase = 0  # 0 -> Y, 1 -> X

    while not exit_pressed(exit_pin):
        bg = Matrix(bg_color)
        d_dot = {key: Dot(bg, red, koord) for key in range(n_dot)}
        frame = [[bg_color for _ in range(m)] for _ in range(n)]  # буфер кадру
        snk, bg, d_dot, len_inc = init_snake(bg, d_dot, frame)
        last_move = 'y'

        while (len(set(snk.pos_snake)) > len(snk.pos_snake) - n_cross) and (not exit_pressed(exit_pin)):

            # 1) прибрати точки, що “вийшли” (по копії ключів)
            for k in list(d_dot.keys()):
                if d_dot[k].dot_out:
                    del d_dot[k]

            # 2) якщо точок нема — створити заново
            if not d_dot:
                free = [p for p in koord if p not in snk.pos_snake]
                d_dot = {key: Dot(bg, red, free) for key in range(n_dot)}

            # 3) рух змії до найближчої точки
            key_min = min_distance(snk.pos_snake[0], d_dot)
            snk, last_move, len_inc, bg = move_snake(snk, d_dot[key_min], last_move, len_inc, bg, d_dot, frame)

            # 4) рух точок + відмітити “зловлені”
            caught = []

            for k in list(d_dot.keys()):
                dot = d_dot[k]

                # еквівалент l_speed_dot.insert(0, l_speed_dot.pop())
                speed_idx = (speed_idx - 1) % len(SPEED_PATTERN)

                if (not dot.dot_out) and SPEED_PATTERN[speed_idx]:
                    axis_y = (axis_phase == 0)  # axis_phase=0 -> Y, 1 -> X
                    dot.move_dot(dot_move_direction2(snk, dot, axis_y))

                    # еквівалент l_last_move.insert(0, l_last_move.pop()) (але тільки коли рухали)
                    axis_phase ^= 1

                if snk.pos_snake[0] == dot.pos:
                    caught.append(k)

            # 5) видалити “зловлені” після проходу
            for k in caught:
                dot = d_dot.get(k)
                if dot is None:
                    continue
                if dot.pos not in bg.l_ban:
                    bg.matrix[dot.pos[0]][dot.pos[1]] = bg_color
                del d_dot[k]
                time.sleep_ms(150)

        render_frame(frame, d_dot, snk, red)
        time.sleep_ms(restart_pause)
        frame_clear(frame, bg_color)
        np_write_matrix(np, frame, n, m)
        # print(len(snk.pos_snake))
        

def start(with_rectangles):
    return koord_by_dot_rect(n, m, dot_rect if with_rectangles else None)


if __name__ == '__main__':
    main_loop(start(True))
    np_clear(np)


    
