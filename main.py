import pygame
import random
import os
import time

pygame.init()

# screen
WIDTH, HEIGHT = 750, 750
WIN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption('Space Invaders')

# font
MAIN_FONT = pygame.font.SysFont('Verdana', 25)
LOST_FONT = pygame.font.SysFont('Verdana', 50)

# background
BG = pygame.transform.scale(pygame.image.load(os.path.join('assets', 'background.png')), (WIDTH, HEIGHT))

# sprites
RED_SHIP = pygame.image.load(os.path.join('assets', 'red_ship.png'))
GREEN_SHIP = pygame.image.load(os.path.join('assets', 'green_ship.png'))
BLUE_SHIP = pygame.image.load(os.path.join('assets', 'blue_ship.png'))
PLAYER_SHIP = pygame.image.load(os.path.join('assets', 'yellow_ship.png'))

RED_LASER = pygame.image.load(os.path.join('assets', 'red_laser.png'))
GREEN_LASER = pygame.image.load(os.path.join('assets', 'green_laser.png'))
BLUE_LASER = pygame.image.load(os.path.join('assets', 'blue_laser.png'))
PLAYER_LASER = pygame.image.load(os.path.join('assets', 'yellow_laser.png'))
POWER_LASER = pygame.image.load(os.path.join('assets', 'power_laser.png'))

HEART = pygame.transform.scale(pygame.image.load(os.path.join('assets', 'heart.png')), (50, 50))
STAR = pygame.transform.scale(pygame.image.load(os.path.join('assets', 'star.png')), (50, 50))
LIGHTNING = pygame.transform.scale(pygame.image.load(os.path.join('assets', 'lightning.png')), (50, 50))

# ship stats
RED_VEL, GREEN_VEL, BLUE_VEL, PLAYER_VEL = 0.5, 1, 1.5, 5
RED_HEALTH, GREEN_HEALTH, BLUE_HEALTH, PLAYER_HEALTH = 30, 20, 10, 100
RED_DMG, GREEN_DMG, BLUE_DMG, PLAYER_DMG = 10, 20, 5, 10
RED_COOLDOWN, GREEN_COOLDOWN, BLUE_COOLDOWN, PLAYER_COOLDOWN = 250, 175, 100, 30
LASER_VEL = 5
SHOOT_CHANCE = 0.7

# powerups
HEALTH_BOOST = 40
SPEED_BOOST = 1.5
DMG_BOOST = 10
DROP_CHANCE = 0.3

# classes
class Ship:
  def __init__(self, x, y):
    self.x = x
    self.y = y
    self.vel = 0
    self.health = 0
    self.dmg = 0
    self.cooldown = 0
    self.cooldown_counter = 0
    self.img = None
    self.laser_img = None
    self.lasers = []

  def get_width(self):
    return self.img.get_width()

  def get_height(self):
    return self.img.get_height()

  def draw(self):
    # cooldown system
    if self.cooldown_counter >= self.cooldown:
      self.cooldown_counter = 0
    elif self.cooldown_counter > 0:
      self.cooldown_counter += 1
      
    # draw everything
    WIN.blit(self.img, (self.x, self.y))
    for laser in self.lasers:
      WIN.blit(laser.img, (laser.x, laser.y))

  def shoot(self):
    if self.cooldown_counter == 0:
      self.cooldown_counter = 1
      # generate lasers
      self.lasers.append(Laser(self.x + (self.get_width() - self.laser_img.get_width())/2, self.y, self.laser_img))

class Laser:
  def __init__(self, x, y, img):
    self.x = x
    self.y = y
    self.img = img

  def off_screen(self):
    return not(self.y + self.img.get_height() > 0 and self.y < HEIGHT)

class Powerup:
  color_map = {
    'red': (HEART, 1),
    'green': (STAR, 300),
    'blue': (LIGHTNING, 300)
  }

  def __init__(self, x, y, color):
    self.x = x
    self.y = y
    self.img, self.duration = self.color_map[color]
    self.color = color
    self.counter = 0
    self.expired = False

  def activate(self, obj):
    if self.color == 'red':
      if not self.expired:
        if obj.health < 100 - HEALTH_BOOST:
          obj.health += HEALTH_BOOST
        else:
          obj.health = 100
    elif self.color == 'blue':
      if not self.expired:
        obj.vel += SPEED_BOOST
      else:
        obj.vel -= SPEED_BOOST
    elif self.color == 'green':
      if not self.expired:
        obj.dmg += DMG_BOOST
        obj.laser_img = POWER_LASER
      else:
        obj.dmg -= DMG_BOOST
        obj.laser_img = PLAYER_LASER

  def off_screen(self):
    return not(self.y + self.img.get_height() > 0 and self.y < HEIGHT)

  def is_expired(self):
    if self.counter < self.duration:
      self.counter += 1
    else:
      self.expired = True
    return self.expired

class Enemy(Ship):
  color_map = {
    'red': (RED_VEL, RED_HEALTH, RED_DMG, RED_COOLDOWN, RED_SHIP, RED_LASER),
    'green': (GREEN_VEL, GREEN_HEALTH, GREEN_DMG, GREEN_COOLDOWN, GREEN_SHIP, GREEN_LASER),
    'blue': (BLUE_VEL, BLUE_HEALTH, BLUE_DMG, BLUE_COOLDOWN, BLUE_SHIP, BLUE_LASER)
  }

  def __init__(self, x, y, color):
    super().__init__(x, y)
    self.vel, self.health, self.dmg, self.cooldown, self.img, self.laser_img = self.color_map[color]
    self.color = color

  def move(self):
    self.y += self.vel

  def move_lasers(self, obj):
    for laser in self.lasers[:]:
      laser.y += LASER_VEL
      if laser.off_screen():
        self.lasers.remove(laser)
      elif collision(laser, obj):
        self.lasers.remove(laser)
        obj.health -= self.dmg

class Player(Ship):
  def __init__(self, x, y):
    super().__init__(x, y)
    self.vel, self.health, self.dmg, self.cooldown, self.img, self.laser_img = PLAYER_VEL, PLAYER_HEALTH, PLAYER_DMG, PLAYER_COOLDOWN, PLAYER_SHIP, PLAYER_LASER
    self.powerups = []

  def move_lasers(self, objs, inventory):
    for laser in self.lasers[:]:
      laser.y -= LASER_VEL
      if laser.off_screen():
        self.lasers.remove(laser)
        continue

      for obj in objs[:]:
        if collision(laser, obj):
          self.lasers.remove(laser)
          obj.health -= self.dmg
          if obj.health <= 0:
            if random.random() < DROP_CHANCE:
              inventory.append(Powerup(obj.x, obj.y, obj.color))
            objs.remove(obj)
          break

# collision detector function
def collision(obj1, obj2):
  obj1_mask = pygame.mask.from_surface(obj1.img)
  obj2_mask = pygame.mask.from_surface(obj2.img)
  return obj1_mask.overlap(obj2_mask, (obj2.x - obj1.x, obj2.y - obj1.y)) != None

# main game function
def main():
  run = True
  FPS = 60
  lives = 5
  level = 0

  player = Player((WIDTH - PLAYER_SHIP.get_width())/2, HEIGHT - PLAYER_SHIP.get_height())
  enemies = []
  powerups = []
  
  clock = pygame.time.Clock()
  start_time = time.time()
  elapsed_time = 0

  # update window function
  def redraw():
    lives_text = MAIN_FONT.render(f'Lives: {lives}', 1, 'white')
    level_text = MAIN_FONT.render(f'Level: {level}', 1, 'white')
    time_text = MAIN_FONT.render(f'Time: {round(elapsed_time)}s', 1, 'white')
    health_text = MAIN_FONT.render('Health:', 1, 'white')

    health_bar = pygame.Rect(health_text.get_width() + 20, time_text.get_height() + 20, 100 * player.health/100, health_text.get_height())
    damage_bar = pygame.Rect(health_bar.x + health_bar.width, health_bar.y, 100 * (1 - player.health/100), health_text.get_height())

    WIN.blit(BG, (0, 0))

    pygame.draw.rect(WIN, 'green', health_bar)
    pygame.draw.rect(WIN, 'red', damage_bar)
    
    player.draw()
    for enemy in enemies[:]:
      enemy.draw()

    player.move_lasers(enemies, powerups)
    
    for powerup in powerups[:]:
      WIN.blit(powerup.img, (powerup.x, powerup.y))
      
    for powerup in player.powerups[:]:
      if powerup.is_expired():
        powerup.activate(player)
        player.powerups.remove(powerup)
    
    WIN.blit(time_text, (10, 10))
    WIN.blit(level_text, (WIDTH - level_text.get_width() - 10, 10))
    WIN.blit(lives_text, (WIDTH - lives_text.get_width() - 10, level_text.get_height() + 20))
    WIN.blit(health_text, (10, time_text.get_height() + 20))

    if lives <= 0 or player.health <= 0:
      lost_text = LOST_FONT.render('You lost!', 1, 'white')
      WIN.blit(lost_text, ((WIDTH - lost_text.get_width())/2, (HEIGHT - lost_text.get_height())/2))
      nonlocal run
      run = False
      pygame.display.update()
      pygame.time.delay(3000)
    
    pygame.display.update()

  # game loop
  while run:
    clock.tick(FPS)
    elapsed_time = time.time() - start_time

    # generate enemies
    if len(enemies) == 0:
      level += 1
      if player.health <= 90:
        player.health += 10
      for i in range(5*level):
        x_pos = random.randint(50, WIDTH - 100)
        y_pos = random.randint(-1000 - 200 * level, -500)
        color = random.choice(['red', 'green', 'blue'])
        enemies.append(Enemy(x_pos, y_pos, color))
        
    # player quits
    for event in pygame.event.get():
      if event.type == pygame.QUIT:
        run = False
        break

    # player controls
    keys = pygame.key.get_pressed()
    if (keys[pygame.K_a] or keys[pygame.K_LEFT]) and player.x - player.vel >= 0:
      player.x -= player.vel
    if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) and player.x + player.vel + player.get_width() <= WIDTH:
      player.x += player.vel
    if (keys[pygame.K_w] or keys[pygame.K_UP]) and player.y - player.vel >= 0:
      player.y -= player.vel
    if (keys[pygame.K_s] or keys[pygame.K_DOWN]) and player.y + player.vel + player.get_height() <= HEIGHT:
      player.y += player.vel
    if keys[pygame.K_SPACE]:
      player.shoot()

    for enemy in enemies[:]:
      enemy.move()
      if random.random() < SHOOT_CHANCE:
        enemy.shoot()
      enemy.move_lasers(player)
      if enemy.y > HEIGHT:
        enemies.remove(enemy)
        lives -= 1
      elif collision(enemy, player):
        player.health -= enemy.health
        enemies.remove(enemy)

    for powerup in powerups[:]:
      powerup.y += 1
      if powerup.off_screen():
        powerups.remove(powerup)
      elif collision(powerup, player):
        powerup.activate(player)
        player.powerups.append(powerup)
        powerups.remove(powerup)

    if player.health < 0:
      player.health = 0
      
    redraw()
  # # end game
  # pygame.quit()

def main_menu():
  title_font = pygame.font.SysFont('Verdana', 60)
  run = True
  while run:
    WIN.blit(BG, (0, 0))
    title_text = title_font.render('Press any key to begin!', 1, 'white')
    WIN.blit(title_text, ((WIDTH - title_text.get_width())/2, (HEIGHT - title_text.get_height())/2))
    pygame.display.update()
    for event in pygame.event.get():
      if event.type == pygame.QUIT:
        run = False
      if event.type == pygame.KEYDOWN:
        main()

  pygame.quit()

if __name__ == '__main__':
  main_menu()