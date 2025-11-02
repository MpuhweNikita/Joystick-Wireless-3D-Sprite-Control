"""
Complete 3D Character Sprite with Bluetooth Joystick Control
Integrated system with serial communication for Arduino/Bluetooth input

Requirements:
pip install pygame PyOpenGL pyserial

Hardware Setup:
- Arduino with HC-05/HC-06 Bluetooth module
- Joystick connected to Arduino
- Bluetooth paired with computer
"""

import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import math
import serial
import serial.tools.list_ports
import threading
import queue
import time

class Robot3D:
    """A creative 3D robot character with articulated limbs"""
    
    def __init__(self):
        self.position = [0, 0, -10]
        self.rotation = [0, 0, 0]
        self.arm_rotation = 0
        self.leg_rotation = 0
        self.head_tilt = 0
        self.jump_offset = 0
        self.is_jumping = False
        self.is_waving = False
        self.is_dancing = False
        self.animation_frame = 0
        
        # Walking animation state
        self.is_walking = False
        self.walk_progress = 0
        self.walk_cycle = 0
        self.target_position = [0, 0, -10]
        self.start_position = [0, 0, -10]
        self.step_size = 0.5
        
        self.colors = {
            'body': (0.2, 0.6, 0.9),
            'head': (0.9, 0.7, 0.2),
            'limbs': (0.3, 0.3, 0.3),
            'eyes': (0.0, 1.0, 0.0),
            'accent': (1.0, 0.2, 0.5)
        }
    
    def draw_cube(self, width, height, depth, color):
        """Draw a colored cube"""
        glColor3f(*color)
        w, h, d = width/2, height/2, depth/2
        
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, d)
        glVertex3f(w, -h, d)
        glVertex3f(w, h, d)
        glVertex3f(-w, h, d)
        
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, h, -d)
        glVertex3f(w, h, -d)
        glVertex3f(w, -h, -d)
        
        glVertex3f(-w, h, -d)
        glVertex3f(-w, h, d)
        glVertex3f(w, h, d)
        glVertex3f(w, h, -d)
        
        glVertex3f(-w, -h, -d)
        glVertex3f(w, -h, -d)
        glVertex3f(w, -h, d)
        glVertex3f(-w, -h, d)
        
        glVertex3f(w, -h, -d)
        glVertex3f(w, h, -d)
        glVertex3f(w, h, d)
        glVertex3f(w, -h, d)
        
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, -h, d)
        glVertex3f(-w, h, d)
        glVertex3f(-w, h, -d)
        glEnd()
    
    def draw_sphere(self, radius, color, slices=20, stacks=20):
        """Draw a colored sphere"""
        glColor3f(*color)
        quad = gluNewQuadric()
        gluSphere(quad, radius, slices, stacks)
    
    def draw_cylinder(self, radius, height, color, slices=20):
        """Draw a colored cylinder"""
        glColor3f(*color)
        quad = gluNewQuadric()
        gluCylinder(quad, radius, radius, height, slices, 1)
    
    def draw_head(self):
        """Draw the robot's head with eyes and antenna"""
        glPushMatrix()
        glTranslatef(0, 1.8, 0)
        glRotatef(self.head_tilt, 1, 0, 0)
        
        self.draw_cube(0.8, 0.8, 0.8, self.colors['head'])
        
        glPushMatrix()
        glTranslatef(-0.2, 0.1, 0.41)
        self.draw_sphere(0.1, self.colors['eyes'])
        glPopMatrix()
        
        glPushMatrix()
        glTranslatef(0.2, 0.1, 0.41)
        self.draw_sphere(0.1, self.colors['eyes'])
        glPopMatrix()
        
        glPushMatrix()
        glTranslatef(0, 0.4, 0)
        glRotatef(-90, 1, 0, 0)
        self.draw_cylinder(0.05, 0.3, self.colors['accent'])
        glTranslatef(0, 0, 0.3)
        self.draw_sphere(0.1, self.colors['accent'])
        glPopMatrix()
        
        glColor3f(0.1, 0.1, 0.1)
        glBegin(GL_LINE_STRIP)
        for i in range(11):
            angle = math.pi * (i / 10.0)
            x = -0.2 + 0.4 * (i / 10.0)
            y = -0.2 - 0.1 * math.sin(angle)
            glVertex3f(x, y, 0.41)
        glEnd()
        
        glPopMatrix()
    
    def draw_body(self):
        """Draw the robot's torso"""
        glPushMatrix()
        glTranslatef(0, 0.5, 0)
        
        self.draw_cube(1.0, 1.5, 0.6, self.colors['body'])
        
        glPushMatrix()
        glTranslatef(0, 0.2, 0.31)
        self.draw_cube(0.5, 0.6, 0.05, self.colors['accent'])
        glPopMatrix()
        
        for i in range(3):
            glPushMatrix()
            glTranslatef(-0.15 + i*0.15, 0.0, 0.35)
            self.draw_sphere(0.05, self.colors['eyes'])
            glPopMatrix()
        
        glPopMatrix()
    
    def draw_arm(self, side):
        """Draw an arm (side: -1 for left, 1 for right)"""
        glPushMatrix()
        glTranslatef(side * 0.7, 0.8, 0)
        
        self.draw_sphere(0.15, self.colors['limbs'])
        
        if self.is_waving and side == 1:
            glRotatef(math.sin(self.animation_frame * 0.2) * 45 + 90, 1, 0, 0)
        elif self.is_walking or self.is_dancing:
            glRotatef(math.sin(self.arm_rotation + side * math.pi) * 20, 1, 0, 0)
        else:
            glRotatef(math.sin(self.arm_rotation + side * math.pi) * 5, 1, 0, 0)
        
        glPushMatrix()
        glTranslatef(0, -0.3, 0)
        self.draw_cube(0.2, 0.6, 0.2, self.colors['limbs'])
        glPopMatrix()
        
        glPushMatrix()
        glTranslatef(0, -0.6, 0)
        self.draw_sphere(0.12, self.colors['limbs'])
        
        glTranslatef(0, -0.3, 0)
        self.draw_cube(0.18, 0.6, 0.18, self.colors['body'])
        
        glTranslatef(0, -0.35, 0)
        self.draw_sphere(0.15, self.colors['accent'])
        glPopMatrix()
        
        glPopMatrix()
    
    def draw_leg(self, side):
        """Draw a leg (side: -1 for left, 1 for right)"""
        glPushMatrix()
        glTranslatef(side * 0.3, -0.3, 0)
        
        self.draw_sphere(0.15, self.colors['limbs'])
        
        if self.is_dancing:
            glRotatef(math.sin(self.animation_frame * 0.3 + side * math.pi) * 30, 1, 0, 0)
        elif self.is_walking:
            glRotatef(math.sin(self.walk_cycle + side * math.pi) * 25, 1, 0, 0)
        
        glPushMatrix()
        glTranslatef(0, -0.4, 0)
        self.draw_cube(0.25, 0.8, 0.25, self.colors['limbs'])
        glPopMatrix()
        
        glPushMatrix()
        glTranslatef(0, -0.8, 0)
        self.draw_sphere(0.13, self.colors['limbs'])
        
        glTranslatef(0, -0.4, 0)
        self.draw_cube(0.22, 0.8, 0.22, self.colors['body'])
        
        glPushMatrix()
        glTranslatef(0, -0.45, 0.1)
        self.draw_cube(0.25, 0.1, 0.4, self.colors['accent'])
        glPopMatrix()
        
        glPopMatrix()
        glPopMatrix()
    
    def start_walking(self, direction):
        """Start a walking animation to move in a direction"""
        if self.is_walking:
            return
        
        self.is_walking = True
        self.walk_progress = 0
        self.start_position = self.position.copy()
        
        angle_rad = math.radians(self.rotation[1])
        
        if direction == 'forward':
            self.target_position[0] = self.position[0] - math.sin(angle_rad) * self.step_size
            self.target_position[2] = self.position[2] - math.cos(angle_rad) * self.step_size
        elif direction == 'backward':
            self.target_position[0] = self.position[0] + math.sin(angle_rad) * self.step_size
            self.target_position[2] = self.position[2] + math.cos(angle_rad) * self.step_size
        elif direction == 'left':
            self.target_position[0] = self.position[0] - math.cos(angle_rad) * self.step_size
            self.target_position[2] = self.position[2] + math.sin(angle_rad) * self.step_size
        elif direction == 'right':
            self.target_position[0] = self.position[0] + math.cos(angle_rad) * self.step_size
            self.target_position[2] = self.position[2] - math.sin(angle_rad) * self.step_size
    
    def update_animation(self):
        """Update animation parameters"""
        self.animation_frame += 1
        
        if self.is_jumping:
            self.jump_offset = abs(math.sin(self.animation_frame * 0.2)) * 1.5
            if self.animation_frame > 30:
                self.is_jumping = False
                self.animation_frame = 0
                self.jump_offset = 0
        
        if self.is_walking:
            self.walk_progress += 0.08
            self.walk_cycle += 0.3
            
            t = min(self.walk_progress, 1.0)
            t_smooth = t * t * (3 - 2 * t)
            
            self.position[0] = self.start_position[0] + (self.target_position[0] - self.start_position[0]) * t_smooth
            self.position[2] = self.start_position[2] + (self.target_position[2] - self.start_position[2]) * t_smooth
            
            self.jump_offset = abs(math.sin(self.walk_progress * math.pi)) * 0.1
            
            if self.walk_progress >= 1.0:
                self.is_walking = False
                self.walk_progress = 0
                self.walk_cycle = 0
                self.jump_offset = 0
                self.position[0] = self.target_position[0]
                self.position[2] = self.target_position[2]
        
        if not self.is_dancing and not self.is_walking:
            self.arm_rotation += 0.02
        elif not self.is_dancing and self.is_walking:
            self.arm_rotation += 0.15
    
    def draw(self):
        """Draw the complete robot"""
        glPushMatrix()
        
        glTranslatef(*self.position)
        glTranslatef(0, self.jump_offset, 0)
        glRotatef(self.rotation[0], 1, 0, 0)
        glRotatef(self.rotation[1], 0, 1, 0)
        glRotatef(self.rotation[2], 0, 0, 1)
        
        self.draw_body()
        self.draw_head()
        self.draw_arm(-1)
        self.draw_arm(1)
        self.draw_leg(-1)
        self.draw_leg(1)
        
        glPopMatrix()


class BluetoothReceiver:
    """Handles Bluetooth serial communication in a separate thread"""
    
    def __init__(self):
        self.serial_conn = None
        self.command_queue = queue.Queue()
        self.running = False
        self.connected = False
        self.port = None
        
    def find_port(self):
        """Find available serial ports"""
        ports = serial.tools.list_ports.comports()
        available_ports = []
        
        print("\n" + "="*60)
        print("Available Serial Ports:")
        print("="*60)
        
        for i, port in enumerate(ports):
            print(f"  [{i}] {port.device} - {port.description}")
            available_ports.append(port.device)
            
            # Auto-detect common Bluetooth devices
            if 'HC-05' in port.description or 'HC-06' in port.description or 'Bluetooth' in port.description:
                print(f"      ^ Bluetooth device detected!")
                self.port = port.device
        
        if not available_ports:
            print("  No serial ports found!")
            print("\nMake sure:")
            print("  1. Arduino/Bluetooth is connected")
            print("  2. Drivers are installed")
            print("  3. Device is paired (for Bluetooth)")
            return None
            
        return available_ports
    
    def connect(self, port=None, baudrate=38400):
        """Connect to serial port"""
        if port:
            self.port = port
        
        if not self.port:
            available = self.find_port()
            if not available:
                return False
                
            if not self.port:  # Still not auto-detected
                try:
                    print("\nEnter port number to use (or 'q' to skip): ", end='')
                    choice = input().strip()
                    if choice.lower() == 'q':
                        print("Skipping Bluetooth connection - keyboard control only")
                        return False
                    idx = int(choice)
                    if 0 <= idx < len(available):
                        self.port = available[idx]
                except (ValueError, IndexError):
                    print("Invalid selection")
                    return False
        
        try:
            print(f"\nConnecting to {self.port} at {baudrate} baud...")
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=baudrate,
                timeout=0.1
            )
            time.sleep(2)  # Wait for connection to stabilize
            self.connected = True
            print("✓ Bluetooth connection established!")
            print("  Listening for joystick commands...\n")
            return True
        except serial.SerialException as e:
            print(f"✗ Connection failed: {e}")
            print("\nTroubleshooting:")
            print("  1. Check if device is paired")
            print("  2. Close other programs using the port")
            print("  3. Try a different baud rate (38400)")
            print("  4. Verify Arduino is powered on")
            return False
    
    def start_listening(self):
        """Start listening thread"""
        if not self.connected:
            return False
            
        self.running = True
        listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        listen_thread.start()
        return True
    
    def _listen_loop(self):
        """Main listening loop (runs in separate thread)"""
        print("Bluetooth listener thread started")
        
        while self.running:
            try:
                if self.serial_conn and self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode('utf-8').strip()
                    if line:
                        print(f"BT → {line}")
                        self.command_queue.put(line)
            except serial.SerialException as e:
                print(f"Serial error: {e}")
                self.connected = False
                break
            except UnicodeDecodeError:
                pass  # Ignore invalid characters
            
            time.sleep(0.01)
    
    def get_command(self):
        """Get next command from queue (non-blocking)"""
        try:
            return self.command_queue.get_nowait()
        except queue.Empty:
            return None
    
    def stop(self):
        """Stop listening and close connection"""
        self.running = False
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            print("Bluetooth connection closed")


class Character3DViewer:
    """Main viewer class for the 3D character with Bluetooth control"""
    
    def __init__(self):
        pygame.init()
        self.display = (800, 600)
        pygame.display.set_mode(self.display, DOUBLEBUF | OPENGL)
        pygame.display.set_caption("3D Robot - Bluetooth Joystick Control")
        
        # Setup OpenGL
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        
        glClearColor(0.1, 0.1, 0.15, 1.0)
        
        glLight(GL_LIGHT0, GL_POSITION, (5, 5, 5, 1))
        glLight(GL_LIGHT0, GL_AMBIENT, (0.5, 0.5, 0.5, 1))
        glLight(GL_LIGHT0, GL_DIFFUSE, (1.0, 1.0, 1.0, 1))
        
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, (self.display[0] / self.display[1]), 0.1, 50.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        
        self.robot = Robot3D()
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Initialize Bluetooth receiver
        self.bt_receiver = BluetoothReceiver()
        
        # Font for status display
        pygame.font.init()
        self.font = pygame.font.Font(None, 24)
    
    def handle_command(self, command):
        """Handle control commands from keyboard or Bluetooth"""
        command = command.lower().strip()
        
        if command == 'forward':
            self.robot.start_walking('forward')
        elif command == 'backward':
            self.robot.start_walking('backward')
        elif command == 'left':
            self.robot.start_walking('left')
        elif command == 'right':
            self.robot.start_walking('right')
        elif command == 'rotate_left':
            self.robot.rotation[1] -= 15
        elif command == 'rotate_right':
            self.robot.rotation[1] += 15
        elif command == 'jump':
            if not self.robot.is_walking:
                self.robot.is_jumping = True
                self.robot.animation_frame = 0
        elif command == 'wave':
            self.robot.is_waving = not self.robot.is_waving
        elif command == 'dance':
            self.robot.is_dancing = not self.robot.is_dancing
        elif command == 'nod':
            self.robot.head_tilt = 20 if self.robot.head_tilt == 0 else 0
        elif command == 'reset':
            self.robot.position = [0, 0, -10]
            self.robot.rotation = [0, 0, 0]
            self.robot.is_waving = False
            self.robot.is_dancing = False
            self.robot.is_walking = False
            self.robot.head_tilt = 0
            self.robot.walk_progress = 0
            self.robot.walk_cycle = 0
    
    def draw_grid(self):
        """Draw a ground grid"""
        glDisable(GL_LIGHTING)
        glColor3f(0.3, 0.3, 0.3)
        glBegin(GL_LINES)
        for i in range(-10, 11):
            glVertex3f(i, -1.5, -20)
            glVertex3f(i, -1.5, 0)
            glVertex3f(-10, -1.5, -20 + i)
            glVertex3f(10, -1.5, -20 + i)
        glEnd()
        glEnable(GL_LIGHTING)
    
    def draw_status_overlay(self):
        """Draw status information on screen"""
        # This is a simplified version - for full 2D overlay on 3D,
        # you'd need to switch to 2D rendering mode
        pass
    
    def run(self):
        """Main rendering loop"""
        print("\n" + "="*60)
        print("3D Robot Character - Bluetooth Joystick Control")
        print("="*60)
        print("\nKeyboard Controls (Backup):")
        print("  Arrow Keys: Move and rotate")
        print("  SPACE: Jump")
        print("  W: Wave")
        print("  D: Dance")
        print("  N: Nod")
        print("  R: Reset")
        print("  ESC: Quit")
        
        # Try to connect Bluetooth
        if self.bt_receiver.connect():
            self.bt_receiver.start_listening()
            print("\n✓ Bluetooth joystick control active!")
        else:
            print("\n⚠ Bluetooth not connected - using keyboard only")
        
        print("\n" + "="*60)
        print("Robot window is ready! Move your joystick or use keyboard.")
        print("="*60 + "\n")
        
        while self.running:
            # Handle pygame events (keyboard)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_UP:
                        self.handle_command('forward')
                    elif event.key == pygame.K_DOWN:
                        self.handle_command('backward')
                    elif event.key == pygame.K_LEFT:
                        self.handle_command('rotate_left')
                    elif event.key == pygame.K_RIGHT:
                        self.handle_command('rotate_right')
                    elif event.key == pygame.K_SPACE:
                        self.handle_command('jump')
                    elif event.key == pygame.K_w:
                        self.handle_command('wave')
                    elif event.key == pygame.K_d:
                        self.handle_command('dance')
                    elif event.key == pygame.K_n:
                        self.handle_command('nod')
                    elif event.key == pygame.K_r:
                        self.handle_command('reset')
            
            # Handle Bluetooth commands
            command = self.bt_receiver.get_command()
            if command:
                self.handle_command(command)
            
            # Clear screen and render
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            glLoadIdentity()
            
            gluLookAt(0, 2, 0, 0, 0, -10, 0, 1, 0)
            
            self.draw_grid()
            self.robot.update_animation()
            self.robot.draw()
            
            pygame.display.flip()
            self.clock.tick(60)
        
        # Cleanup
        self.bt_receiver.stop()
        pygame.quit()


if __name__ == '__main__':
    try:
        viewer = Character3DViewer()
        viewer.run()
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to exit...")