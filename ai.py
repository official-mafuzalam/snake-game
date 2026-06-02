import pygame
import random
import numpy as np
import pickle
import os
from collections import deque
import sys

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 400
WINDOW_HEIGHT = 400
GRID_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
FPS = 60  # Faster training

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
DARK_GREEN = (0, 200, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
PURPLE = (128, 0, 128)
ORANGE = (255, 165, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_GRAY = (40, 40, 40)

# Directions
UP = 0
RIGHT = 1
DOWN = 2
LEFT = 3

class Snake:
    def __init__(self):
        self.reset()
    
    def reset(self):
        # Start in the middle
        self.positions = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = random.choice([UP, RIGHT, DOWN, LEFT])  # Random start direction
        self.grow_flag = False
        self.steps_since_food = 0
        self.alive_steps = 0
        self.visited_positions = set()  # Track visited positions to detect loops
        self.visited_positions.add(self.positions[0])
        
    def move(self):
        head = self.positions[0]
        if self.direction == UP:
            new_head = (head[0], head[1] - 1)
        elif self.direction == RIGHT:
            new_head = (head[0] + 1, head[1])
        elif self.direction == DOWN:
            new_head = (head[0], head[1] + 1)
        else:  # LEFT
            new_head = (head[0] - 1, head[1])
        
        # Check boundaries
        if (new_head[0] < 0 or new_head[0] >= GRID_WIDTH or 
            new_head[1] < 0 or new_head[1] >= GRID_HEIGHT):
            return False
        
        self.positions.insert(0, new_head)
        self.visited_positions.add(new_head)
        
        if not self.grow_flag:
            removed = self.positions.pop()
            # Only remove from visited if it's not still in positions
            if removed not in self.positions:
                self.visited_positions.discard(removed)
        else:
            self.grow_flag = False
            self.steps_since_food = 0
            
        self.steps_since_food += 1
        self.alive_steps += 1
        return True
        
    def grow(self):
        self.grow_flag = True
        
    def check_self_collision(self):
        return self.positions[0] in self.positions[1:]
    
    def get_head(self):
        return self.positions[0]
    
    def get_distance_to_food(self, food_pos):
        head = self.positions[0]
        return abs(head[0] - food_pos[0]) + abs(head[1] - food_pos[1])
    
    def get_loop_penalty(self):
        """Calculate if snake is stuck in a loop"""
        # If visited positions ratio is low, snake might be looping
        unique_ratio = len(self.visited_positions) / max(1, self.alive_steps)
        return max(0, 0.5 - unique_ratio)  # Higher penalty for more loops
    
    def get_state_vector(self, food_pos):
        """Enhanced state representation with more features"""
        head = self.positions[0]
        
        # Danger detection in all 4 directions
        danger_up = self._check_danger(UP)
        danger_right = self._check_danger(RIGHT)
        danger_down = self._check_danger(DOWN)
        danger_left = self._check_danger(LEFT)
        
        # Food direction (continuous values)
        food_dx = food_pos[0] - head[0]
        food_dy = food_pos[1] - head[1]
        
        # Normalize food direction to [-1, 0, 1]
        food_dir_x = np.sign(food_dx)
        food_dir_y = np.sign(food_dy)
        
        # Distance to food (normalized)
        max_distance = GRID_WIDTH + GRID_HEIGHT
        distance_to_food = self.get_distance_to_food(food_pos) / max_distance
        
        # Snake length (normalized)
        snake_length = len(self.positions) / (GRID_WIDTH * GRID_HEIGHT)
        
        # Current direction one-hot
        dir_up = 1 if self.direction == UP else 0
        dir_right = 1 if self.direction == RIGHT else 0
        dir_down = 1 if self.direction == DOWN else 0
        dir_left = 1 if self.direction == LEFT else 0
        
        # Food visibility (can we see food in each direction?)
        food_up = self._check_food_direction(food_pos, UP)
        food_right = self._check_food_direction(food_pos, RIGHT)
        food_down = self._check_food_direction(food_pos, DOWN)
        food_left = self._check_food_direction(food_pos, LEFT)
        
        return np.array([
            danger_up, danger_right, danger_down, danger_left,
            food_dir_x, food_dir_y,
            distance_to_food,
            snake_length,
            dir_up, dir_right, dir_down, dir_left,
            food_up, food_right, food_down, food_left
        ], dtype=np.float32)
    
    def _check_danger(self, direction):
        head = self.positions[0]
        
        if direction == UP:
            next_pos = (head[0], head[1] - 1)
        elif direction == RIGHT:
            next_pos = (head[0] + 1, head[1])
        elif direction == DOWN:
            next_pos = (head[0], head[1] + 1)
        else:
            next_pos = (head[0] - 1, head[1])
        
        # Check wall collision
        if (next_pos[0] < 0 or next_pos[0] >= GRID_WIDTH or 
            next_pos[1] < 0 or next_pos[1] >= GRID_HEIGHT):
            return 1
        
        # Check self collision
        if next_pos in self.positions:
            return 1
            
        return 0
    
    def _check_food_direction(self, food_pos, direction):
        """Check if food is in a given direction from head"""
        head = self.positions[0]
        
        if direction == UP:
            return 1 if food_pos[1] < head[1] else 0
        elif direction == DOWN:
            return 1 if food_pos[1] > head[1] else 0
        elif direction == LEFT:
            return 1 if food_pos[0] < head[0] else 0
        else:  # RIGHT
            return 1 if food_pos[0] > head[0] else 0

class Food:
    def __init__(self):
        self.position = (0, 0)
        
    def reset(self, snake_positions):
        self.randomize_position(snake_positions)
        
    def randomize_position(self, snake_positions):
        if len(snake_positions) >= GRID_WIDTH * GRID_HEIGHT:
            return
            
        # Try to place food in unexplored areas
        empty_cells = []
        for x in range(GRID_WIDTH):
            for y in range(GRID_HEIGHT):
                if (x, y) not in snake_positions:
                    empty_cells.append((x, y))
        
        if empty_cells:
            self.position = random.choice(empty_cells)
        else:
            # Fallback to random
            attempts = 0
            while attempts < 1000:
                self.position = (random.randint(0, GRID_WIDTH - 1),
                                random.randint(0, GRID_HEIGHT - 1))
                if self.position not in snake_positions:
                    break
                attempts += 1

class QLearningAgent:
    def __init__(self, state_size=16, action_size=3):
        self.state_size = state_size
        self.action_size = action_size
        self.lr = 0.1
        self.gamma = 0.95
        self.epsilon = 1.0
        self.epsilon_min = 0.01
        self.epsilon_decay = 0.999  # Slightly faster decay
        self.q_table = {}
        
        # Experience replay memory
        self.memory = deque(maxlen=10000)
        self.batch_size = 32
        self.update_frequency = 4
        self.steps_since_update = 0
        
        # Tracking
        self.training_rewards = deque(maxlen=100)
        self.best_score = 0
        self.successful_episodes = 0
        
    def get_action(self, state, training=True):
        if training and random.random() < self.epsilon:
            return random.randint(0, self.action_size - 1)
        
        state_tuple = tuple(state)
        if state_tuple not in self.q_table:
            self.q_table[state_tuple] = np.zeros(self.action_size)
        
        return np.argmax(self.q_table[state_tuple])
    
    def remember(self, state, action, reward, next_state, done):
        """Store experience for replay"""
        self.memory.append((state, action, reward, next_state, done))
    
    def replay(self):
        """Experience replay: learn from past experiences"""
        if len(self.memory) < self.batch_size:
            return
        
        batch = random.sample(self.memory, self.batch_size)
        for state, action, reward, next_state, done in batch:
            state_tuple = tuple(state)
            next_state_tuple = tuple(next_state)
            
            if state_tuple not in self.q_table:
                self.q_table[state_tuple] = np.zeros(self.action_size)
            if next_state_tuple not in self.q_table:
                self.q_table[next_state_tuple] = np.zeros(self.action_size)
            
            current_q = self.q_table[state_tuple][action]
            
            if done:
                target = reward
            else:
                target = reward + self.gamma * np.max(self.q_table[next_state_tuple])
            
            self.q_table[state_tuple][action] = current_q + self.lr * (target - current_q)
    
    def update(self, state, action, reward, next_state, done):
        """Standard update with experience storage"""
        self.remember(state, action, reward, next_state, done)
        
        self.steps_since_update += 1
        if self.steps_since_update >= self.update_frequency:
            self.replay()
            self.steps_since_update = 0
        
        if done:
            if reward > 0:  # Successful episode (ate at least one food)
                self.successful_episodes += 1
            
            # Decay epsilon based on success rate
            if self.successful_episodes > 10:
                success_rate = self.successful_episodes / 100
                self.epsilon = max(self.epsilon_min, 
                                  self.epsilon * (1 - success_rate * 0.01))
            else:
                if self.epsilon > self.epsilon_min:
                    self.epsilon *= self.epsilon_decay
    
    def save_model(self, filename="snake_ai_model.pkl"):
        with open(filename, 'wb') as f:
            pickle.dump({
                'q_table': self.q_table,
                'epsilon': self.epsilon,
                'best_score': self.best_score,
                'successful_episodes': self.successful_episodes
            }, f)
        print(f"Model saved to {filename}")
    
    def load_model(self, filename="snake_ai_model.pkl"):
        if os.path.exists(filename):
            with open(filename, 'rb') as f:
                data = pickle.load(f)
                self.q_table = data['q_table']
                self.epsilon = data.get('epsilon', 0.1)
                self.best_score = data.get('best_score', 0)
                self.successful_episodes = data.get('successful_episodes', 0)
            print(f"Model loaded from {filename}")
            return True
        return False

class Game:
    def __init__(self, ai_mode=False, train_mode=True):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake Game AI - Advanced Training")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 18)
        
        self.ai_mode = ai_mode
        self.train_mode = train_mode
        
        self.snake = Snake()
        self.food = Food()
        self.agent = QLearningAgent()
        
        # Training parameters
        self.training_speed = 1
        self.frame_count = 0
        self.episode_reward = 0
        
        if ai_mode and not train_mode:
            self.agent.load_model()
            self.agent.epsilon = 0
            
        self.reset_game()
        self.stats = {
            'games_played': 0,
            'high_score': 0,
            'total_score': 0,
            'steps_survived': 0,
            'foods_eaten': 0,
            'successful_games': 0
        }
        
    def reset_game(self):
        self.snake.reset()
        self.food.reset(self.snake.positions)
        self.score = 0
        self.game_over = False
        self.steps = 0
        self.max_steps = GRID_WIDTH * GRID_HEIGHT * 3  # More steps allowed
        self.previous_distance = self.snake.get_distance_to_food(self.food.position)
        self.episode_reward = 0
        self.foods_eaten_this_episode = 0
        
    def calculate_reward(self, move_valid, ate_food, collision, distance):
        """Enhanced reward function with shaping"""
        if not move_valid or collision:
            return -20  # Strong penalty for death
            
        if ate_food:
            self.foods_eaten_this_episode += 1
            # Progressive reward: more reward for consecutive foods
            consecutive_bonus = min(10, self.foods_eaten_this_episode * 2)
            return 30 + consecutive_bonus
            
        # Distance-based reward (shaped reward)
        distance_change = self.previous_distance - distance
        distance_reward = distance_change * 2.0  # Stronger distance signal
        
        # Survival reward (increases with steps)
        survival_reward = 0.1
        
        # Loop penalty
        loop_penalty = -self.snake.get_loop_penalty() * 5
        
        # Encourage exploring new areas
        head = self.snake.get_head()
        exploration_bonus = 0.5 if head not in self.snake.visited_positions else 0
        
        # Starvation penalty
        starvation = -0.2 if self.snake.steps_since_food > 30 else 0
        
        return distance_reward + survival_reward + loop_penalty + exploration_bonus + starvation
    
    def step(self, action=None):
        if self.game_over:
            return None, 0, True
            
        if self.ai_mode:
            current_state = self.snake.get_state_vector(self.food.position)
            
            if action is None:
                action = self.agent.get_action(current_state, training=self.train_mode)
            
            # Convert action to direction
            if action == 0:  # Straight
                new_direction = self.snake.direction
            elif action == 1:  # Right
                new_direction = (self.snake.direction + 1) % 4
            else:  # Left
                new_direction = (self.snake.direction - 1) % 4
            
            self.snake.direction = new_direction
        
        # Move snake
        move_valid = self.snake.move()
        
        # Get new distance
        current_distance = self.snake.get_distance_to_food(self.food.position)
        
        # Check events
        ate_food = self.snake.get_head() == self.food.position
        collision = self.snake.check_self_collision() if move_valid else False
        
        # Calculate reward
        reward = self.calculate_reward(move_valid, ate_food, collision, current_distance)
        self.episode_reward += reward
        
        # Handle food eating
        if ate_food:
            self.snake.grow()
            self.score += 10
            self.stats['foods_eaten'] += 1
            self.food.randomize_position(self.snake.positions)
            
            if self.score > self.stats['high_score']:
                self.stats['high_score'] = self.score
                if self.score > self.agent.best_score:
                    self.agent.best_score = self.score
                    self.agent.save_model("best_model.pkl")
        
        # Check game over
        game_over = False
        if not move_valid or collision:
            game_over = True
            self.game_over = True
        elif self.snake.steps_since_food > self.max_steps:
            game_over = True
            self.game_over = True
            reward -= 15
        
        self.steps += 1
        self.previous_distance = current_distance
        
        if self.ai_mode:
            return current_state, reward, game_over
        return None, reward, game_over
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_SPACE:
                    if self.game_over:
                        self.reset_game()
                elif event.key == pygame.K_t and self.ai_mode:
                    self.train_mode = not self.train_mode
                    mode = "TRAINING" if self.train_mode else "PLAYING"
                    print(f"Switched to {mode} mode")
                elif event.key == pygame.K_s and self.ai_mode:
                    self.agent.save_model()
                elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                    self.training_speed = min(20, self.training_speed + 1)
                    print(f"Training speed: {self.training_speed}x")
                elif event.key == pygame.K_MINUS:
                    self.training_speed = max(1, self.training_speed - 1)
                    print(f"Training speed: {self.training_speed}x")
                elif event.key == pygame.K_r:
                    # Reset learning stats
                    self.agent.successful_episodes = 0
                    print("Reset success counter")
                    
        return True
    
    def update_ai(self):
        for _ in range(self.training_speed):
            if self.game_over:
                self.stats['games_played'] += 1
                self.stats['total_score'] += self.score
                self.stats['steps_survived'] += self.steps
                
                if self.foods_eaten_this_episode > 0:
                    self.stats['successful_games'] += 1
                
                # Print progress more frequently
                if self.stats['games_played'] % 25 == 0:
                    avg_score = self.stats['total_score'] / self.stats['games_played']
                    avg_steps = self.stats['steps_survived'] / self.stats['games_played']
                    success_rate = (self.stats['successful_games'] / self.stats['games_played']) * 100
                    print(f"Game {self.stats['games_played']}: Score={self.score}, "
                          f"Avg={avg_score:.2f}, Steps={avg_steps:.0f}, "
                          f"Success={success_rate:.1f}%, ε={self.agent.epsilon:.4f}")
                
                self.reset_game()
                if not self.train_mode:
                    break
            
            # Get current state
            current_state = self.snake.get_state_vector(self.food.position)
            
            # Get action from AI
            action = self.agent.get_action(current_state, training=self.train_mode)
            
            # Take step
            next_state, reward, done = self.step(action)
            
            # Update Q-table
            if self.train_mode and next_state is not None:
                self.agent.update(current_state, action, reward, next_state, done)
    
    def draw(self):
        self.screen.fill(BLACK)
        
        # Draw grid
        for x in range(0, WINDOW_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, DARK_GRAY, (x, 0), (x, WINDOW_HEIGHT), 1)
        for y in range(0, WINDOW_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, DARK_GRAY, (0, y), (WINDOW_WIDTH, y), 1)
        
        # Draw snake with gradient
        for i, position in enumerate(self.snake.positions):
            x = position[0] * GRID_SIZE + 1
            y = position[1] * GRID_SIZE + 1
            rect = pygame.Rect(x, y, GRID_SIZE - 2, GRID_SIZE - 2)
            
            if i == 0:
                pygame.draw.rect(self.screen, GREEN, rect)
                # Draw eyes
                eye_size = 2
                if self.snake.direction == UP:
                    pygame.draw.circle(self.screen, BLACK, (x + 5, y + 5), eye_size)
                    pygame.draw.circle(self.screen, BLACK, (x + 14, y + 5), eye_size)
                elif self.snake.direction == DOWN:
                    pygame.draw.circle(self.screen, BLACK, (x + 5, y + 14), eye_size)
                    pygame.draw.circle(self.screen, BLACK, (x + 14, y + 14), eye_size)
                elif self.snake.direction == LEFT:
                    pygame.draw.circle(self.screen, BLACK, (x + 5, y + 5), eye_size)
                    pygame.draw.circle(self.screen, BLACK, (x + 5, y + 14), eye_size)
                else:
                    pygame.draw.circle(self.screen, BLACK, (x + 14, y + 5), eye_size)
                    pygame.draw.circle(self.screen, BLACK, (x + 14, y + 14), eye_size)
            else:
                # Heat map based on age
                age_factor = i / len(self.snake.positions)
                color = (0, int(200 * (1 - age_factor)), int(100 * age_factor))
                pygame.draw.rect(self.screen, color, rect)
        
        # Draw food
        x = self.food.position[0] * GRID_SIZE + 1
        y = self.food.position[1] * GRID_SIZE + 1
        pygame.draw.rect(self.screen, RED, (x, y, GRID_SIZE - 2, GRID_SIZE - 2))
        pygame.draw.circle(self.screen, YELLOW, (x + 5, y + 5), 3)
        
        # Draw stats
        self.draw_stats()
        
        pygame.display.flip()
    
    def draw_stats(self):
        # Score and games
        score_text = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))
        
        games_text = self.small_font.render(f"Games: {self.stats['games_played']}", True, LIGHT_GRAY)
        self.screen.blit(games_text, (10, 35))
        
        if self.stats['games_played'] > 0:
            avg_text = self.small_font.render(
                f"Avg: {self.stats['total_score']/self.stats['games_played']:.1f}", 
                True, LIGHT_GRAY)
            self.screen.blit(avg_text, (10, 50))
            
            success_rate = (self.stats['successful_games'] / self.stats['games_played']) * 100
            success_text = self.small_font.render(
                f"Success: {success_rate:.1f}%", True, GREEN if success_rate > 10 else ORANGE)
            self.screen.blit(success_text, (10, 65))
        
        # Epsilon and speed
        eps_text = self.small_font.render(f"ε: {self.agent.epsilon:.4f}", True, YELLOW)
        self.screen.blit(eps_text, (WINDOW_WIDTH - 100, 10))
        
        speed_text = self.small_font.render(f"Speed: {self.training_speed}x", True, BLUE)
        self.screen.blit(speed_text, (WINDOW_WIDTH - 100, 25))
        
        mode_text = self.small_font.render(
            "TRAIN" if self.train_mode else "PLAY", 
            True, GREEN if self.train_mode else BLUE)
        self.screen.blit(mode_text, (WINDOW_WIDTH - 100, 40))
        
        # Memory size
        memory_text = self.small_font.render(f"Mem: {len(self.agent.memory)}", True, PURPLE)
        self.screen.blit(memory_text, (WINDOW_WIDTH - 100, 55))
        
        # Controls hint
        hint = "T:mode S:save +/-:speed R:reset"
        hint_text = self.small_font.render(hint, True, GRAY)
        self.screen.blit(hint_text, (10, WINDOW_HEIGHT - 20))

def main():
    print("=" * 50)
    print("SNAKE GAME AI - ADVANCED TRAINING")
    print("=" * 50)
    print("\nWhat's New:")
    print("• Experience replay - learns from past games")
    print("• Better reward shaping - learns faster")
    print("• Loop detection - avoids getting stuck")
    print("• Success rate tracking - measures real progress")
    print("• Heat map visualization - see snake age")
    print("\nControls:")
    print("  T - Toggle Training/Playing")
    print("  S - Save model")
    print("  +/- - Change speed (1-20x)")
    print("  R - Reset success counter")
    print("  SPACE - Restart")
    print("  ESC - Quit")
    print("\n" + "=" * 50)
    
    try:
        game = Game(ai_mode=True, train_mode=True)
        
        if os.path.exists("best_model.pkl"):
            load_choice = input("Found existing model. Load it? (y/n): ").lower()
            if load_choice == 'y':
                game.agent.load_model("best_model.pkl")
                print(f"Continuing from previous training (best score: {game.agent.best_score})")
        
        print("\nStarting enhanced training...")
        print("Watch the success rate - this shows real learning!\n")
        
        running = True
        while running:
            running = game.handle_events()
            game.update_ai()
            game.draw()
            game.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()
        
    except KeyboardInterrupt:
        print("\n\nTraining interrupted. Saving model...")
        game.agent.save_model("interrupted_model.pkl")
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    main()