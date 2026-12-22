import math
from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import Qt, QPoint, Signal
from PySide6.QtGui import QColor, QSurfaceFormat

try:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    import OpenGL.GL as gl
    import OpenGL.GLU as glu
    HAS_OPENGL = True
except ImportError:
    # Fallback if no PyOpenGL
    from PySide6.QtWidgets import QWidget as QOpenGLWidget
    HAS_OPENGL = False


class OpenGLViewport3D(QOpenGLWidget):
    """
    OpenGL-based 3D Viewport.
    Matches API of Viewport3D to be seamlessly swapped into main_window.py.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        
        if not HAS_OPENGL:
            return
            
        # Camera parameters
        self.camera_distance = 20.0
        self.camera_rot_x = 30.0  # elevation
        self.camera_rot_y = 45.0  # azimuth
        self.camera_target = [0.0, 0.0, 0.0]

        # Mouse state
        self.last_mouse_pos = QPoint()
        
        # Scene data
        self.members = []  # List of dicts representing solids
        self.nodes = []

        # Setup surface format for anti-aliasing
        fmt = QSurfaceFormat()
        fmt.setSamples(4)
        self.setFormat(fmt)

    def initializeGL(self):
        if not HAS_OPENGL:
            return
        
        # Clear color: #0f1217 -> RGB: 15, 18, 23
        gl.glClearColor(15/255.0, 18/255.0, 23/255.0, 1.0)
        
        gl.glEnable(gl.GL_DEPTH_TEST)
        gl.glEnable(gl.GL_CULL_FACE)
        gl.glEnable(gl.GL_LIGHTING)
        gl.glEnable(gl.GL_LIGHT0)
        gl.glEnable(gl.GL_COLOR_MATERIAL)
        
        # Smooth shading
        gl.glShadeModel(gl.GL_SMOOTH)
        
        # Light settings
        ambient_light = [0.2, 0.2, 0.2, 1.0]
        diffuse_light = [0.8, 0.8, 0.8, 1.0]
        specular_light = [1.0, 1.0, 1.0, 1.0]
        light_position = [50.0, 50.0, 50.0, 1.0]
        
        gl.glLightfv(gl.GL_LIGHT0, gl.GL_AMBIENT, ambient_light)
        gl.glLightfv(gl.GL_LIGHT0, gl.GL_DIFFUSE, diffuse_light)
        gl.glLightfv(gl.GL_LIGHT0, gl.GL_SPECULAR, specular_light)
        gl.glLightfv(gl.GL_LIGHT0, gl.GL_POSITION, light_position)
        
        # Material properties
        gl.glColorMaterial(gl.GL_FRONT_AND_BACK, gl.GL_AMBIENT_AND_DIFFUSE)
        mat_specular = [0.5, 0.5, 0.5, 1.0]
        mat_shininess = [50.0]
        gl.glMaterialfv(gl.GL_FRONT, gl.GL_SPECULAR, mat_specular)
        gl.glMaterialfv(gl.GL_FRONT, gl.GL_SHININESS, mat_shininess)

    def resizeGL(self, w, h):
        if not HAS_OPENGL:
            return
            
        gl.glViewport(0, 0, w, h)
        gl.glMatrixMode(gl.GL_PROJECTION)
        gl.glLoadIdentity()
        
        aspect = float(w) / float(h if h > 0 else 1)
        glu.gluPerspective(45.0, aspect, 0.1, 1000.0)
        
        gl.glMatrixMode(gl.GL_MODELVIEW)

    def paintGL(self):
        if not HAS_OPENGL:
            return
            
        gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)
        gl.glLoadIdentity()

        # Camera setup
        # Calculate eye position based on spherical coordinates
        rad_x = math.radians(self.camera_rot_x)
        rad_y = math.radians(self.camera_rot_y)
        
        eye_x = self.camera_target[0] + self.camera_distance * math.cos(rad_x) * math.sin(rad_y)
        eye_y = self.camera_target[1] + self.camera_distance * math.sin(rad_x)
        eye_z = self.camera_target[2] + self.camera_distance * math.cos(rad_x) * math.cos(rad_y)
        
        # Up vector logic to avoid flipping
        up_y = 1.0 if math.cos(rad_x) > 0 else -1.0
        
        glu.gluLookAt(eye_x, eye_y, eye_z,
                      self.camera_target[0], self.camera_target[1], self.camera_target[2],
                      0.0, up_y, 0.0)

        # Draw grid
        self._draw_grid()
        
        # Draw axes
        self._draw_axes()
        
        # Draw members
        self._draw_members()

    def _draw_grid(self, size=10, step=1):
        gl.glDisable(gl.GL_LIGHTING)
        gl.glBegin(gl.GL_LINES)
        gl.glColor3f(0.3, 0.3, 0.3)
        for i in range(-size, size + 1, step):
            # Lines along Z
            gl.glVertex3f(i, 0, -size)
            gl.glVertex3f(i, 0, size)
            # Lines along X
            gl.glVertex3f(-size, 0, i)
            gl.glVertex3f(size, 0, i)
        gl.glEnd()
        gl.glEnable(gl.GL_LIGHTING)

    def _draw_axes(self, length=2.0):
        gl.glDisable(gl.GL_LIGHTING)
        gl.glBegin(gl.GL_LINES)
        # X axis - Red
        gl.glColor3f(1.0, 0.0, 0.0)
        gl.glVertex3f(0.0, 0.0, 0.0)
        gl.glVertex3f(length, 0.0, 0.0)
        # Y axis - Green
        gl.glColor3f(0.0, 1.0, 0.0)
        gl.glVertex3f(0.0, 0.0, 0.0)
        gl.glVertex3f(0.0, length, 0.0)
        # Z axis - Blue
        gl.glColor3f(0.0, 0.5, 1.0)
        gl.glVertex3f(0.0, 0.0, 0.0)
        gl.glVertex3f(0.0, 0.0, length)
        gl.glEnd()
        gl.glEnable(gl.GL_LIGHTING)

    def _draw_members(self):
        # Placeholder for drawing extruded members
        for member in self.members:
            # Expected member format: dict with start, end, profile type etc.
            # Simplified drawing just to show concept
            gl.glPushMatrix()
            # ... translation/rotation/extrusion based on member data
            gl.glPopMatrix()
            pass

        # Draw simple box at center to verify it works if no members
        if not self.members:
            gl.glPushMatrix()
            gl.glColor3f(0.7, 0.7, 0.7)
            # draw simple cube
            size = 0.5
            gl.glBegin(gl.GL_QUADS)
            
            # Top
            gl.glNormal3f(0.0, 1.0, 0.0)
            gl.glVertex3f(-size, size, -size)
            gl.glVertex3f(-size, size, size)
            gl.glVertex3f(size, size, size)
            gl.glVertex3f(size, size, -size)
            
            # Bottom
            gl.glNormal3f(0.0, -1.0, 0.0)
            gl.glVertex3f(-size, -size, size)
            gl.glVertex3f(-size, -size, -size)
            gl.glVertex3f(size, -size, -size)
            gl.glVertex3f(size, -size, size)
            
            # Front
            gl.glNormal3f(0.0, 0.0, 1.0)
            gl.glVertex3f(-size, -size, size)
            gl.glVertex3f(size, -size, size)
            gl.glVertex3f(size, size, size)
            gl.glVertex3f(-size, size, size)
            
            # Back
            gl.glNormal3f(0.0, 0.0, -1.0)
            gl.glVertex3f(size, -size, -size)
            gl.glVertex3f(-size, -size, -size)
            gl.glVertex3f(-size, size, -size)
            gl.glVertex3f(size, size, -size)
            
            # Left
            gl.glNormal3f(-1.0, 0.0, 0.0)
            gl.glVertex3f(-size, -size, -size)
            gl.glVertex3f(-size, -size, size)
            gl.glVertex3f(-size, size, size)
            gl.glVertex3f(-size, size, -size)
            
            # Right
            gl.glNormal3f(1.0, 0.0, 0.0)
            gl.glVertex3f(size, -size, size)
            gl.glVertex3f(size, -size, -size)
            gl.glVertex3f(size, size, -size)
            gl.glVertex3f(size, size, size)
            
            gl.glEnd()
            gl.glPopMatrix()

    # --- Interaction ---

    def mousePressEvent(self, event):
        self.last_mouse_pos = event.position()

    def mouseMoveEvent(self, event):
        if not HAS_OPENGL:
            return
            
        dx = event.position().x() - self.last_mouse_pos.x()
        dy = event.position().y() - self.last_mouse_pos.y()

        if event.buttons() & Qt.LeftButton:
            # Orbit
            self.camera_rot_y -= dx * 0.5
            self.camera_rot_x -= dy * 0.5
            
            # Clamp X rotation (elevation)
            self.camera_rot_x = max(-89.0, min(89.0, self.camera_rot_x))
            
        elif event.buttons() & Qt.RightButton:
            # Pan
            rad_x = math.radians(self.camera_rot_x)
            rad_y = math.radians(self.camera_rot_y)
            
            # Right vector
            right_x = math.cos(rad_y)
            right_z = -math.sin(rad_y)
            
            # Up vector
            up_x = -math.sin(rad_x) * math.sin(rad_y)
            up_y = math.cos(rad_x)
            up_z = -math.sin(rad_x) * math.cos(rad_y)
            
            pan_speed = self.camera_distance * 0.002
            
            self.camera_target[0] -= (right_x * dx - up_x * dy) * pan_speed
            self.camera_target[1] -= (-up_y * dy) * pan_speed
            self.camera_target[2] -= (right_z * dx - up_z * dy) * pan_speed

        self.last_mouse_pos = event.position()
        self.update()

    def wheelEvent(self, event):
        if not HAS_OPENGL:
            return
            
        delta = event.angleDelta().y()
        if delta > 0:
            self.camera_distance *= 0.9  # Zoom in
        elif delta < 0:
            self.camera_distance *= 1.1  # Zoom out
            
        self.camera_distance = max(1.0, min(1000.0, self.camera_distance))
        self.update()

    # --- API Matching Viewport3D ---
    def set_model_data(self, nodes, members, plates=None):
        self.nodes = nodes
        self.members = members
        # add plates support if needed
        if HAS_OPENGL:
            self.update()
            
    def clear(self):
        self.nodes = []
        self.members = []
        if HAS_OPENGL:
            self.update()
