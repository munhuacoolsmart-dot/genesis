import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import random
import json
import os

# --- 1. SETTINGS & INFRASTRUCTURE ---
SAVE_FILE = "genesis_singularity.json"
BUILDINGS = {
    'HOUSE':    {'color': (0.2, 0.6, 1.0), 'cost': 50,  'tier': 1},
    'RAIL':     {'color': (1.0, 1.0, 1.0), 'cost': 15,  'tier': 1},
    'PARK':     {'color': (0.0, 0.8, 0.4), 'cost': 80,  'tier': 1},
    'BUSINESS': {'color': (0.0, 1.0, 0.6), 'cost': 200, 'tier': 2},
    'HOSPITAL': {'color': (0.2, 1.0, 0.2), 'cost': 150, 'tier': 2},
    'CASINO':   {'color': (1.0, 0.2, 0.2), 'cost': 300, 'tier': 3},
    'SHIELD':   {'color': (0.6, 0.0, 1.0), 'cost': 250, 'tier': 3},
    'LANDMARK': {'color': (1.0, 0.9, 0.0), 'cost': 900, 'tier': 4}
}

class Citizen:
    def __init__(self, x, y, dna=None, wealth=0, gen=1, family="Alpha"):
        self.x, self.y = x, y
        self.target = [random.uniform(-18, 18), random.uniform(-12, 12)]
        self.dna = dna if dna else [0.09, 1.1] # [Speed, Mutation/Fertility]
        self.energy, self.wealth, self.gen, self.family = 100, wealth, gen, family
        self.married = False

    def update(self, city, citizens, flare_active):
        speed, drain = self.dna[0], 0.06
        for s in city:
            dist = ((self.x - s['x'])**2 + (self.y - s['y'])**2)**0.5
            if s['t'] == 'RAIL' and dist < 0.6: speed *= 5; drain = 0
            if s['t'] == 'HOSPITAL' and dist < 4.0: self.energy = min(150, self.energy + 0.5)
            if s['t'] == 'BUSINESS' and dist < 1.0: self.wealth += 2
            if s['t'] == 'CASINO' and dist < 1.0 and random.random() < 0.01:
                self.wealth = self.wealth * 2 if random.random() > 0.5 else 0

        # Marriage & Inheritance
        if not self.married and self.energy > 80:
            for p in citizens:
                if p != self and not p.married and ((self.x-p.x)**2 + (self.y-p.y)**2)**0.5 < 0.5:
                    self.married = p.married = True
                    inheritance = (self.wealth + p.wealth) // 2
                    citizens.append(Citizen(self.x, self.y, [self.dna[0], self.dna[1]], inheritance, self.gen+1, self.family))

        self.energy -= drain
        t_dist = ((self.target[0]-self.x)**2 + (self.target[1]-self.y)**2)**0.5
        if t_dist < 0.5: self.target = [random.uniform(-18, 18), random.uniform(-12, 12)]
        else:
            self.x += ((self.target[0]-self.x)/t_dist) * speed
            self.y += ((self.target[1]-self.y)/t_dist) * speed
        return self.energy > 0

# --- 2. RENDERING & UTILS ---
def draw_rect(x, y, s, color, alpha=1.0):
    glBegin(GL_QUADS); glColor4f(color[0], color[1], color[2], alpha)
    glVertex3f(x-s, y-s, 0); glVertex3f(x+s, y-s, 0); glVertex3f(x+s, y+s, 0); glVertex3f(x-s, y+s, 0)
    glEnd()

def main():
    pygame.init()
    pygame.display.set_mode((1280, 720), DOUBLEBUF | OPENGL)
    gluPerspective(45, 1.77, 0.1, 100.0); glTranslatef(0, 0, -35)
    
    money, city, citizens, predators = 1500, [], [], []
    cursor, frame, selected, flare = [0, 0], 0, 'HOUSE', 0
    leaderboard = {}

    while True:
        frame += 1
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glClearColor(0, 0.01, 0.03, 1)

        # Disasters & Tiers
        pop = len(citizens)
        current_tier = 4 if pop >= 100 else 3 if pop >= 50 else 2 if pop >= 20 else 1
        if frame % 2000 == 0:
            if random.random() > 0.5: flare = 400
            elif city: city.remove(random.choice(city))
        if flare > 0: flare -= 1

        # Predators
        if frame % 1000 == 0: predators.append([random.uniform(-18, 18), 12])
        for p in predators[:]:
            p[1] -= 0.1
            draw_rect(p[0], p[1], 0.15, (1, 0, 0))
            if flare == 0: # Shields delete predators
                for s in city:
                    if s['t'] == 'SHIELD' and ((p[0]-s['x'])**2 + (p[1]-s['y'])**2)**0.5 < 5.0:
                        predators.remove(p); break
            if p[1] < -12: predators.remove(p)

        # Event Loop
        for event in pygame.event.get():
            if event.type == QUIT: pygame.quit(); return
            if event.type == KEYDOWN:
                m = {K_1:'HOUSE', K_2:'RAIL', K_3:'PARK', K_4:'BUSINESS', K_5:'HOSPITAL', K_6:'CASINO', K_7:'SHIELD', K_8:'LANDMARK'}
                if event.key in m and current_tier >= BUILDINGS[m[event.key]]['tier']: selected = m[event.key]
                if event.key == K_SPACE and money >= BUILDINGS[selected]['cost']:
                    money -= BUILDINGS[selected]['cost']
                    city.append({'x': round(cursor[0]), 'y': round(cursor[1]), 't': selected})
                    if selected == 'HOUSE':
                        f_name = random.choice(["Sol", "Lun", "Neo", "Arc"])
                        citizens.append(Citizen(cursor[0], cursor[1], family=f_name))

        # Update Life & Leaderboard
        for c in citizens[:]:
            eaten = any(((c.x-p[0])**2 + (c.y-p[1])**2)**0.5 < 0.4 for p in predators)
            if eaten or not c.update(city, citizens, flare > 0):
                leaderboard[c.family] = max(leaderboard.get(c.family, 0), c.gen)
                citizens.remove(c)
            else:
                draw_rect(c.x, c.y, 0.08, (0, 1, 1) if c.gen > 1 else (1, 1, 1), 0.8)

        # Visuals
        keys = pygame.key.get_pressed()
        if keys[K_UP]: cursor[1]+=0.3
        if keys[K_DOWN]: cursor[1]-=0.3
        if keys[K_LEFT]: cursor[0]-=0.3
        if keys[K_RIGHT]: cursor[0]+=0.3
        
        for s in city:
            alpha = 0.2 if s['t'] == 'SHIELD' and flare > 0 else 0.6
            draw_rect(s['x'], s['y'], 0.45 if s['t'] != 'RAIL' else 0.15, BUILDINGS[s['t']]['color'], alpha)

        if frame % 300 == 0:
            money += (pop * 10) + sum(c.wealth for c in citizens)
            for c in citizens: c.wealth = 0
            print(f"TIER: {current_tier} | POP: {pop} | FUNDS: {money} | FLARE: {flare}")

        draw_rect(round(cursor[0]), round(cursor[1]), 0.5, (1, 1, 0), 0.2)
        pygame.display.flip(); pygame.time.Clock().tick(60)

if __name__ == "__main__": main()