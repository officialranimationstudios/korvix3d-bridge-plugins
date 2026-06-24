"""
GPU Progress Overlay for Korvix3D Blender Add-on
Draws progress bar in 3D viewport using GPU drawing
"""

import bpy
import gpu
from gpu_extras.batch import batch_for_shader
import blf


class ProgressOverlay:
    """GPU-drawn progress bar overlay in 3D viewport"""
    
    _draw_handlers = []  # List of draw handlers (one per viewport)
    _is_active = False
    _progress = 0.0
    _operation_name = "Exporting..."
    _stop_timer = None  # Timer for delayed stop
    
    @staticmethod
    def _draw_callback():
        """Draw callback for GPU overlay"""
        if not ProgressOverlay._is_active:
            return
        
        # Get context - in draw callbacks, we need to get region from window manager
        # Try to get region from current context
        try:
            context = bpy.context
            region = context.region if context else None
        except:
            region = None
        
        # If region not available from context, try to get it from window manager
        if not region:
            try:
                for window in bpy.context.window_manager.windows:
                    for area in window.screen.areas:
                        if area.type == 'VIEW_3D':
                            region = area.regions[-1]  # Get the main region
                            break
                    if region:
                        break
            except:
                pass
        
        if not region:
            return
        
        width = region.width
        height = region.height
        
        # Container box dimensions
        box_width = 260
        box_height = 80
        box_x = 30  # Left padding
        box_y = 30  # Bottom padding
        box_radius = 8  # Rounded corners
        
        # Progress bar dimensions (inside the box)
        bar_width = box_width - 40  # 20px padding on each side
        bar_height = 4  # Thin bar
        bar_x = box_x + 20
        bar_y = box_y + 20
        
        # Progress fill width
        fill_width = int(bar_width * (ProgressOverlay._progress / 100.0))
        
        # Setup GPU state for transparency
        gpu.state.blend_set('ALPHA')
        gpu.state.depth_test_set('NONE')
        
        # Get shader for drawing
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        
        # Helper function to draw rounded rectangle
        def draw_rounded_rect(x, y, w, h, radius, color):
            """Draw a rounded rectangle with proper rounded corners"""
            import math
            
            if radius > min(w, h) / 2:
                radius = min(w, h) / 2
            
            # Draw main rectangles
            # Center
            vertices = [
                (x + radius, y + radius),
                (x + w - radius, y + radius),
                (x + w - radius, y + h - radius),
                (x + radius, y + h - radius)
            ]
            indices = [(0, 1, 2), (0, 2, 3)]
            batch = batch_for_shader(shader, 'TRIS', {"pos": vertices}, indices=indices)
            shader.bind()
            shader.uniform_float("color", color)
            batch.draw(shader)
            
            # Top bar
            vertices = [
                (x + radius, y + h - radius),
                (x + w - radius, y + h - radius),
                (x + w - radius, y + h),
                (x + radius, y + h)
            ]
            indices = [(0, 1, 2), (0, 2, 3)]
            batch = batch_for_shader(shader, 'TRIS', {"pos": vertices}, indices=indices)
            shader.bind()
            shader.uniform_float("color", color)
            batch.draw(shader)
            
            # Bottom bar
            vertices = [
                (x + radius, y),
                (x + w - radius, y),
                (x + w - radius, y + radius),
                (x + radius, y + radius)
            ]
            indices = [(0, 1, 2), (0, 2, 3)]
            batch = batch_for_shader(shader, 'TRIS', {"pos": vertices}, indices=indices)
            shader.bind()
            shader.uniform_float("color", color)
            batch.draw(shader)
            
            # Left bar
            vertices = [
                (x, y + radius),
                (x + radius, y + radius),
                (x + radius, y + h - radius),
                (x, y + h - radius)
            ]
            indices = [(0, 1, 2), (0, 2, 3)]
            batch = batch_for_shader(shader, 'TRIS', {"pos": vertices}, indices=indices)
            shader.bind()
            shader.uniform_float("color", color)
            batch.draw(shader)
            
            # Right bar
            vertices = [
                (x + w - radius, y + radius),
                (x + w, y + radius),
                (x + w, y + h - radius),
                (x + w - radius, y + h - radius)
            ]
            indices = [(0, 1, 2), (0, 2, 3)]
            batch = batch_for_shader(shader, 'TRIS', {"pos": vertices}, indices=indices)
            shader.bind()
            shader.uniform_float("color", color)
            batch.draw(shader)
            
            # Draw corners using triangle fans
            segments = 8
            corner_data = [
                (x + radius, y + radius, math.pi, 1.5 * math.pi),  # Bottom-left
                (x + w - radius, y + radius, 1.5 * math.pi, 2 * math.pi),  # Bottom-right
                (x + w - radius, y + h - radius, 0, 0.5 * math.pi),  # Top-right
                (x + radius, y + h - radius, 0.5 * math.pi, math.pi)  # Top-left
            ]
            
            for cx, cy, start_angle, end_angle in corner_data:
                vertices = [(cx, cy)]
                for i in range(segments + 1):
                    angle = start_angle + (end_angle - start_angle) * i / segments
                    px = cx + radius * math.cos(angle)
                    py = cy + radius * math.sin(angle)
                    vertices.append((px, py))
                
                indices = [(0, i, i + 1) for i in range(1, len(vertices) - 1)]
                batch = batch_for_shader(shader, 'TRIS', {"pos": vertices}, indices=indices)
                shader.bind()
                shader.uniform_float("color", color)
                batch.draw(shader)
        
        # Draw container box (dark semi-transparent background)
        box_color = (0.0, 0.0, 0.0, 0.7)  # Dark with 70% opacity
        draw_rounded_rect(box_x, box_y, box_width, box_height, box_radius, box_color)
        
        # Draw text (main label)
        font_id = 0
        main_text = ProgressOverlay._operation_name
        
        blf.size(font_id, 14)
        blf.color(font_id, 1.0, 1.0, 1.0, 1.0)  # White
        blf.position(font_id, box_x + 20, box_y + box_height - 30, 0)
        blf.draw(font_id, main_text)
        
        # Draw progress percentage text
        progress_text = f"Progress: {int(ProgressOverlay._progress)}%"
        blf.size(font_id, 11)
        blf.color(font_id, 0.8, 0.8, 0.8, 1.0)  # Light gray
        blf.position(font_id, box_x + 20, box_y + 35, 0)
        blf.draw(font_id, progress_text)
        
        # Draw progress bar background (dark gray track)
        track_color = (0.2, 0.2, 0.2, 0.8)
        draw_rounded_rect(bar_x, bar_y, bar_width, bar_height, bar_height / 2, track_color)
        
        # Draw progress fill (green)
        if fill_width > 0:
            effective_fill_width = max(bar_height, min(fill_width, bar_width))
            fill_color = (0.3, 0.8, 0.4, 1.0)  # Green
            draw_rounded_rect(bar_x, bar_y, effective_fill_width, bar_height, bar_height / 2, fill_color)
        
        # Reset GPU state
        gpu.state.blend_set('NONE')
    
    @staticmethod
    def start(operation_name="Exporting..."):
        """Start the progress overlay"""
        if ProgressOverlay._is_active:
            ProgressOverlay.stop()
        
        ProgressOverlay._is_active = True
        ProgressOverlay._progress = 0.0
        ProgressOverlay._operation_name = operation_name
        
        # Register draw handler for all 3D viewports
        ProgressOverlay._draw_handlers = []
        
        # Find all 3D viewports and add draw handlers
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    for space in area.spaces:
                        if space.type == 'VIEW_3D':
                            handler = space.draw_handler_add(
                                ProgressOverlay._draw_callback,
                                (),
                                'WINDOW',
                                'POST_PIXEL'
                            )
                            ProgressOverlay._draw_handlers.append((space, handler))
                            # Trigger redraw
                            area.tag_redraw()
        
        print(f"[Korvix3D] Progress overlay started: {operation_name}")
    
    @staticmethod
    def update(progress, operation_name=None):
        """Update progress value and optionally operation name"""
        if not ProgressOverlay._is_active:
            return
        
        ProgressOverlay._progress = max(0.0, min(100.0, float(progress)))
        if operation_name is not None:
            ProgressOverlay._operation_name = operation_name
        
        # Trigger redraw for all 3D viewports
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    
    @staticmethod
    def stop(immediate=False):
        """Stop and remove the progress overlay
        
        Args:
            immediate: If True, stop immediately. If False, wait 5 seconds after completion.
        """
        # Cancel any existing delayed stop timer
        if ProgressOverlay._stop_timer is not None:
            try:
                bpy.app.timers.unregister(ProgressOverlay._stop_timer)
            except:
                pass
            ProgressOverlay._stop_timer = None
        
        if immediate:
            ProgressOverlay._stop_immediate()
        else:
            # Schedule delayed stop after 5 seconds
            ProgressOverlay._stop_timer = bpy.app.timers.register(
                ProgressOverlay._stop_immediate,
                first_interval=5.0
            )
    
    @staticmethod
    def _stop_immediate():
        """Immediately stop and remove the progress overlay"""
        if not ProgressOverlay._is_active:
            ProgressOverlay._stop_timer = None
            return None  # Stop timer
        
        ProgressOverlay._is_active = False
        
        # Remove all draw handlers
        for space, handler in ProgressOverlay._draw_handlers:
            try:
                space.draw_handler_remove(handler, 'WINDOW')
            except Exception as e:
                print(f"[Korvix3D] Error removing draw handler: {e}")
        
        ProgressOverlay._draw_handlers = []
        ProgressOverlay._stop_timer = None
        
        # Trigger redraw for all 3D viewports to clear overlay
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
        
        print("[Korvix3D] Progress overlay stopped")
        return None  # Stop timer
    
    @staticmethod
    def is_active():
        """Check if overlay is currently active"""
        return ProgressOverlay._is_active
