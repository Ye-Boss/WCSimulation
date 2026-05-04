##########################################
野老板 2024-06-18
##########################################

import pygame
import random
import math
import numpy as np

# =========================================================
# 初始化
# =========================================================

# 初始化pygame
pygame.init()

# 窗口尺寸
WIDTH = 1650
HEIGHT = 920

# 创建窗口
screen = pygame.display.set_mode((WIDTH, HEIGHT))

# 设置窗口标题
pygame.display.set_caption("厕所排队仿真系统（带完整标注版）")

# 时钟控制帧率
clock = pygame.time.Clock()
FPS = 60

# =========================================================
# 颜色定义
# =========================================================

# 基础颜色
WHITE = (245, 245, 245)
BLACK = (20, 20, 20)

# 男/女性别颜色
BLUE = (80, 140, 255)
PINK = (255, 120, 180)

# 状态颜色
GREEN = (0, 200, 100)   # 空闲
RED = (255, 80, 80)     # 使用中
YELLOW = (255, 220, 0)  # 预约

PURPLE = (170, 0, 255)

# 背景区域颜色
LIGHTBLUE = (220, 235, 255)
LIGHTPINK = (255, 225, 240)

# =========================================================
# 参数
# =========================================================

# 人流到达概率（每帧生成新人物概率）
MALE_ARRIVAL_PROB = 0.015  
FEMALE_ARRIVAL_PROB = 0.015  

# 移动速度
MOVE_SPEED = 4   

# 厕位数量
MALE_URINAL_COUNT = 4   # 男厕小便池数量
MALE_TOILET_COUNT = 4   # 男厕马桶数量
FEMALE_TOILET_COUNT = 12   # 女厕马桶数量

# 最大同时使用人数
MAX_INSIDE_MALE = MALE_URINAL_COUNT + MALE_TOILET_COUNT
MAX_INSIDE_FEMALE = FEMALE_TOILET_COUNT

# 使用类型概率（小便 or 大便）
MALE_URINE_PROB = 0.85   # 男性小便的概率
FEMALE_URINE_PROB = 0.85   # 女性小便的概率

# 行为概率（手机/生理/疾病）
MALE_PHONE_PROB = 0.20   # 男性使用厕所时玩手机的概率
FEMALE_PHONE_PROB = 0.20  # 女性使用厕所时玩手机的概率

DIARRHEA_PROB = 0.03   # 腹泻概率
PERIOD_PROB = 0.15    # 女性生理期概率

# 使用时间均值
MALE_URINE_TIME = 6   # 男性小便平均时间（秒）
MALE_TOILET_TIME = 25  # 男性大便平均时间（秒）
FEMALE_URINE_TIME = 12  # 女性小便平均时间（秒）
FEMALE_TOILET_TIME = 35  # 女性大便平均时间（秒）


# =========================================================
# 行为对时间的影响系数
# =========================================================

PHONE_EFFECT = 0.4      # 玩手机延长40%
DIARRHEA_EFFECT = 0.6   # 腹泻大幅延长
PERIOD_EFFECT = 0.3     # 生理期轻度延长

# =========================================================
# 字体设置（中文支持）
# =========================================================

font = pygame.font.SysFont("simhei", 18)
small_font = pygame.font.SysFont("simhei", 14)
big_font = pygame.font.SysFont("simhei", 30)

# =========================================================
# 时间分布（对数正态分布）
# =========================================================

def lognormal_time(mean, sigma=0.4):
    # 将均值转换为log空间参数
    mu = np.log(mean) - 0.5 * sigma ** 2
    # 生成随机使用时间
    return np.random.lognormal(mu, sigma)

# =========================================================
# 自动网格布局函数（防止厕所重叠/越界）
# =========================================================

def grid(area, n, cols):

    x, y, w, h = area
    res = []

    # 计算行数
    rows = math.ceil(n / cols)

    for i in range(n):

        # 当前行列索引
        r = i // cols
        c = i % cols

        # 计算中心位置
        px = x + (c + 0.5) * (w / cols)
        py = y + (r + 0.5) * (h / rows)

        res.append((px, py))

    return res

# =========================================================
# 厕位类
# =========================================================

class Stall:

    def __init__(self, x, y, stype):

        # 位置
        self.x = x
        self.y = y

        # 类型：小便池 / 马桶
        self.type = stype

        # 状态：空闲/预约/使用
        self.status = "empty"

        # 当前使用者
        self.owner = None

# =========================================================
# 人物类
# =========================================================

class Person:

    ID = 0

    def __init__(self, gender):

        # 唯一ID
        self.id = Person.ID
        Person.ID += 1

        # 性别
        self.gender = gender

        # 半径（显示大小）
        self.radius = 10

        # 初始位置
        self.x = 50
        self.y = 250 if gender == "male" else 650

        # 目标位置
        self.tx = self.x
        self.ty = self.y

        # 初始状态
        self.state = "walk_to_queue"

        # 目标厕位
        self.target_stall = None

        # =====================================================
        # 行为属性
        # =====================================================

        # 使用类型
        self.need = "urine" if random.random() < (
            MALE_URINE_PROB if gender=="male" else FEMALE_URINE_PROB
        ) else "toilet"

        # 是否玩手机
        self.phone = random.random() < (
            MALE_PHONE_PROB if gender=="male" else FEMALE_PHONE_PROB
        )

        # 是否腹泻
        self.sick = random.random() < DIARRHEA_PROB

        # 女性生理期
        self.period = (gender=="female" and random.random()<PERIOD_PROB)

        # =====================================================
        # 使用时间（加入行为影响🔥）
        # =====================================================

        base = MALE_URINE_TIME if self.need=="urine" else MALE_TOILET_TIME
        if gender == "female":
            base = FEMALE_URINE_TIME if self.need=="urine" else FEMALE_TOILET_TIME

        factor = 0

        # 玩手机
        if self.phone:
            factor += PHONE_EFFECT

        # 腹泻
        if self.sick:
            factor += DIARRHEA_EFFECT

        # 生理期
        if self.period:
            factor += PERIOD_EFFECT

        # 合成影响后的基础时间
        base = base * (1 + factor)

        self.use_time = lognormal_time(base)
        self.remaining = self.use_time * FPS

        # 颜色
        self.color = BLUE if gender=="male" else PINK

    # =====================================================
    # 移动函数
    # =====================================================
    def move(self):

        dx, dy = self.tx - self.x, self.ty - self.y
        d = math.sqrt(dx*dx + dy*dy)

        if d < MOVE_SPEED:
            self.x, self.y = self.tx, self.ty
            return True

        self.x += MOVE_SPEED * dx / d
        self.y += MOVE_SPEED * dy / d
        return False

    # =====================================================
    # 状态更新
    # =====================================================
    def update(self):

        # 去排队
        if self.state == "walk_to_queue":
            if self.move():
                self.state = "queue"

        # 排队中
        elif self.state == "queue":
            self.move()

        # 去厕所
        elif self.state == "walk_to_stall":
            if self.move():
                self.state = "using"
                self.target_stall.status = "occupied"

        # 使用中
        elif self.state == "using":
            self.remaining -= 1
            if self.remaining <= 0:
                self.target_stall.status = "empty"
                self.state = "done"

    # =====================================================
    # 绘制人物
    # =====================================================
    def draw(self):

        # 人物主体
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

        # 使用类型标注
        screen.blit(
            small_font.render("小" if self.need=="urine" else "大", True, WHITE),
            (self.x-5, self.y-8)
        )

        # 手机标记
        if self.phone:
            pygame.draw.circle(screen, YELLOW, (int(self.x-6), int(self.y-14)), 3)

        # 疾病标记
        if self.sick:
            pygame.draw.circle(screen, RED, (int(self.x+6), int(self.y-14)), 3)

        # 生理期标记
        if self.period:
            pygame.draw.circle(screen, PURPLE, (int(self.x), int(self.y+14)), 3)

# =========================================================
# 区域定义（男厕 / 女厕）
# =========================================================

male_area = pygame.Rect(350, 100, 450, 400)
female_area = pygame.Rect(950, 100, 450, 550)

# 出入口
male_door = (575, 500)
female_door = (1175, 650)

# =========================================================
# 厕位生成（自动布局）
# =========================================================

male_stalls = []
female_stalls = []

# 男厕：小便池 + 马桶
male_urinals = grid((380, 120, 380, 140), MALE_URINAL_COUNT, 4)
male_toilets = grid((380, 270, 380, 180), MALE_TOILET_COUNT, 3)

# 女厕：全部马桶
female_toilets = grid((1000, 120, 350, 500), FEMALE_TOILET_COUNT, 3)

# 创建对象
for x,y in male_urinals:
    male_stalls.append(Stall(x,y,"urinal"))

for x,y in male_toilets:
    male_stalls.append(Stall(x,y,"toilet"))

for x,y in female_toilets:
    female_stalls.append(Stall(x,y,"toilet"))

# =========================================================
# 队列 & 人群
# =========================================================

male_queue = []
female_queue = []
people = []

# =========================================================
# 队列更新
# =========================================================

def update_queue():

    # 男队列排列
    for i,p in enumerate(male_queue):
        p.tx = male_door[0]
        p.ty = male_door[1] + i*28

    # 女队列排列
    for i,p in enumerate(female_queue):
        p.tx = female_door[0]
        p.ty = female_door[1] + i*28

# =========================================================
# 厕位分配逻辑
# =========================================================

def assign():

    # 男厕分配
    for p in male_queue[:]:

        if p.state!="queue":
            continue

        # ❗修改点：男生如果是“大便”，不能用 urinal
        if p.need == "toilet":
            cand = [s for s in male_stalls if s.status=="empty" and s.type=="toilet"]
        else:
            cand = [s for s in male_stalls if s.status=="empty"]

        if cand:
            s = random.choice(cand)
            s.status="reserved"

            p.target_stall = s
            p.tx, p.ty = s.x, s.y
            p.state="walk_to_stall"

            male_queue.remove(p)

    # 女厕分配
    for p in female_queue[:]:

        if p.state!="queue":
            continue

        # ❗修改点：女性同样，大便只能去马桶
        if p.need == "toilet":
            cand = [s for s in female_stalls if s.status=="empty" and s.type=="toilet"]
        else:
            cand = [s for s in female_stalls if s.status=="empty"]

        if cand:
            s = random.choice(cand)
            s.status="reserved"

            p.target_stall = s
            p.tx, p.ty = s.x, s.y
            p.state="walk_to_stall"

            female_queue.remove(p)

# =========================================================
# 主循环
# =========================================================

running=True

while running:

    clock.tick(FPS)
    screen.fill(WHITE)

    # 退出事件
    for e in pygame.event.get():
        if e.type==pygame.QUIT:
            running=False

    # 人流生成
    if random.random()<MALE_ARRIVAL_PROB:
        p=Person("male")
        male_queue.append(p)
        people.append(p)

    if random.random()<FEMALE_ARRIVAL_PROB:
        p=Person("female")
        female_queue.append(p)
        people.append(p)

    update_queue()
    assign()

    # 更新人物状态
    for p in people[:]:
        p.update()
        if p.state=="done":
            people.remove(p)

    # =====================================================
    # 绘制区域
    # =====================================================

    pygame.draw.rect(screen,LIGHTBLUE,male_area)
    pygame.draw.rect(screen,LIGHTPINK,female_area)
    pygame.draw.rect(screen,BLACK,male_area,3)
    pygame.draw.rect(screen,BLACK,female_area,3)

    # 门
    pygame.draw.rect(screen,GREEN,(male_door[0]-35,male_door[1]-5,70,10))
    pygame.draw.rect(screen,GREEN,(female_door[0]-35,female_door[1]-5,70,10))

    # 标题
    screen.blit(big_font.render("男厕",True,BLUE),(470,40))
    screen.blit(big_font.render("女厕",True,PINK),(1060,40))

    # =====================================================
    # 厕位绘制 + 标注
    # =====================================================

    for s in male_stalls:

        c = GREEN if s.status=="empty" else YELLOW if s.status=="reserved" else RED
        pygame.draw.rect(screen,c,(s.x,s.y,45,45))

        label = "小便池" if s.type=="urinal" else "马桶"
        screen.blit(small_font.render(label,True,BLACK),(s.x-8,s.y-18))

    for s in female_stalls:

        c = GREEN if s.status=="empty" else YELLOW if s.status=="reserved" else RED
        pygame.draw.rect(screen,c,(s.x,s.y,55,55))

        screen.blit(small_font.render("马桶",True,BLACK),(s.x-8,s.y-18))

    # 人物
    for p in people:
        p.draw()

    # 队列信息
    screen.blit(font.render(f"男队列:{len(male_queue)}",True,BLACK),(40,40))
    screen.blit(font.render(f"女队列:{len(female_queue)}",True,BLACK),(40,65))

    # 图例说明
    screen.blit(font.render("绿色=空闲 黄色=预约 红色=使用中",True,BLACK),(40,860))
    screen.blit(font.render("黄色点=玩手机 红点=腹泻 紫点=生理期",True,BLACK),(40,885))

    pygame.display.flip()

pygame.quit()