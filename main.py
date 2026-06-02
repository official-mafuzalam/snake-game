import pygame
import random
import sys

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 600
WINDOW_HEIGHT = 600
GRID_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
FPS = 10

# Colors (RGB)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
DARK_GREEN = (0, 200, 0)
BLUE = (0, 0, 255)
GRAY = (128, 128, 128)

# Directions
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

class Snake:
    def __init__(self):
        # Start with 3 segments in the middle of the screen
        self.positions = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = RIGHT
        self.grow_flag = False
        
    def move(self):
        head = self.positions[0]
        dx, dy = self.direction
        new_head = (head[0] + dx, head[1] + dy)
        
        # Check for wall collision (wrap around)
        new_head = (new_head[0] % GRID_WIDTH, new_head[1] % GRID_HEIGHT)
        
        # Insert new head
        self.positions.insert(0, new_head)
        
        # Remove tail if not growing
        if not self.grow_flag:
            self.positions.pop()
        else:
            self.grow_flag = False
            
    def grow(self):
        self.grow_flag = True
        
    def check_collision(self):
        head = self.positions[0]
        # Check if head collides with body
        return head in self.positions[1:]
    
    def change_direction(self, new_direction):
        # Prevent snake from going back into itself
        if (new_direction[0] * -1, new_direction[1] * -1) != self.direction:
            self.direction = new_direction
            
    def draw(self, screen):
        for i, position in enumerate(self.positions):
            x = position[0] * GRID_SIZE
            y = position[1] * GRID_SIZE
            rect = pygame.Rect(x, y, GRID_SIZE - 2, GRID_SIZE - 2)
            
            # Head is brighter than body
            if i == 0:
                pygame.draw.rect(screen, GREEN, rect)
                pygame.draw.rect(screen, DARK_GREEN, rect, 2)
            else:
                pygame.draw.rect(screen, DARK_GREEN, rect)
                pygame.draw.rect(screen, GREEN, rect, 1)

class Food:
    def __init__(self):
        self.position = (0, 0)
        self.randomize_position()
        
    def randomize_position(self):
        self.position = (random.randint(0, GRID_WIDTH - 1),
                        random.randint(0, GRID_HEIGHT - 1))
        
    def draw(self, screen):
        x = self.position[0] * GRID_SIZE
        y = self.position[1] * GRID_SIZE
        rect = pygame.Rect(x, y, GRID_SIZE - 2, GRID_SIZE - 2)
        pygame.draw.rect(screen, RED, rect)
        pygame.draw.circle(screen, WHITE, 
                          (x + GRID_SIZE // 2, y + GRID_SIZE // 2), 
                          GRID_SIZE // 4)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.reset_game()
        
    def reset_game(self):
        self.snake = Snake()
        self.food = Food()
        self.score = 0
        self.game_over = False
        self.paused = False
        self.high_score = self.load_high_score()
        
    def load_high_score(self):
        try:
            with open("highscore.txt", "r") as f:
                return int(f.read())
        except:
            return 0
            
    def save_high_score(self):
        if self.score > self.high_score:
            with open("highscore.txt", "w") as f:
                f.write(str(self.score))
                
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            if event.type == pygame.KEYDOWN:
                if self.game_over:
                    if event.key == pygame.K_SPACE:
                        self.reset_game()
                    elif event.key == pygame.K_ESCAPE:
                        return False
                        
                elif event.key == pygame.K_p:
                    self.paused = not self.paused
                    
                elif not self.paused:
                    if event.key == pygame.K_UP or event.key == pygame.K_w:
                        self.snake.change_direction(UP)
                    elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                        self.snake.change_direction(DOWN)
                    elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                        self.snake.change_direction(LEFT)
                    elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                        self.snake.change_direction(RIGHT)
                        
        return True
        
    def update(self):
        if self.game_over or self.paused:
            return
            
        self.snake.move()
        
        # Check collision with food
        if self.snake.positions[0] == self.food.position:
            self.snake.grow()
            self.score += 10
            self.food.randomize_position()
            
            # Make sure food doesn't spawn on snake
            while self.food.position in self.snake.positions:
                self.food.randomize_position()
                
        # Check collision with self
        if self.snake.check_collision():
            self.game_over = True
            self.save_high_score()
            
    def draw_grid(self):
        for x in range(0, WINDOW_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, GRAY, (x, 0), (x, WINDOW_HEIGHT), 1)
        for y in range(0, WINDOW_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, GRAY, (0, y), (WINDOW_WIDTH, y), 1)
            
    def draw_text(self, text, font, color, x, y, center=False):
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        if center:
            text_rect.center = (x, y)
        else:
            text_rect.topleft = (x, y)
        self.screen.blit(text_surface, text_rect)
        
    def draw(self):
        self.screen.fill(BLACK)
        self.draw_grid()
        
        self.snake.draw(self.screen)
        self.food.draw(self.screen)
        
        # Draw score and high score
        self.draw_text(f"Score: {self.score}", self.font, WHITE, 10, 10)
        self.draw_text(f"High Score: {self.high_score}", self.small_font, GRAY, 10, 50)
        
        if self.paused:
            # Draw pause overlay
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
            overlay.set_alpha(128)
            overlay.fill(BLACK)
            self.screen.blit(overlay, (0, 0))
            self.draw_text("PAUSED", self.font, WHITE, 
                          WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2, center=True)
            self.draw_text("Press P to resume", self.small_font, GRAY,
                          WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 40, center=True)
                          
        elif self.game_over:
            # Draw game over overlay
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill(BLACK)
            self.screen.blit(overlay, (0, 0))
            self.draw_text("GAME OVER", self.font, RED,
                          WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 40, center=True)
            self.draw_text(f"Final Score: {self.score}", self.font, WHITE,
                          WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2, center=True)
            if self.score == self.high_score and self.score > 0:
                self.draw_text("NEW HIGH SCORE!", self.small_font, GREEN,
                              WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 40, center=True)
            self.draw_text("Press SPACE to play again", self.small_font, GRAY,
                          WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 80, center=True)
            self.draw_text("Press ESC to quit", self.small_font, GRAY,
                          WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 110, center=True)
        
        pygame.display.flip()
        
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
            
        pygame.quit()
        sys.exit()

def main():
    game = Game()
    game.run()

if __name__ == "__main__":
    main()