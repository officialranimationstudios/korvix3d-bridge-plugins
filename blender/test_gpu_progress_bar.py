"""
Test script for GPU Progress Bar Overlay
Run this in Blender's Script Editor to test GPU drawing functionality
"""

import bpy
import gpu
from gpu_extras.batch import batch_for_shader
import blf

# Global state
_draw_handler = None
_progress = 0.0
_is_active = False
_operation_name = "Exporting: Asset name"

def draw_callback():
    """Draw callback for GPU overlay"""
    global _progress, _is_active, _operation_name
    
    if not _is_active:
        return
    
    # Get region
    try:
        context = bpy.context
        region = context.region if context else None
    except:
        region = None
    
    if not region:
        try:
            for window in bpy.context.window_manager.windows:
                for area in window.screen.areas:
                    if area.type == 'VIEW_3D':
                        region = area.regions[-1]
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
    fill_width = int(bar_width * (_progress / 100.0))
    
    # Setup GPU state
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_test_set('NONE')
    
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
    main_text = _operation_name
    
    blf.size(font_id, 14)
    blf.color(font_id, 1.0, 1.0, 1.0, 1.0)  # White
    blf.position(font_id, box_x + 20, box_y + box_height - 30, 0)
    blf.draw(font_id, main_text)
    
    # Draw progress percentage text
    progress_text = f"Progress: {int(_progress)}%"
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

def start_test():
    """Start the test progress bar"""
    global _draw_handler, _is_active, _progress
    
    if _is_active:
        print("Test already running. Stop it first with stop_test()")
        return
    
    _is_active = True
    _progress = 0.0
    
    # Find 3D viewport and add draw handler
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        _draw_handler = space.draw_handler_add(
                            draw_callback,
                            (),
                            'WINDOW',
                            'POST_PIXEL'
                        )
                        area.tag_redraw()
                        print(f"Test progress bar started in viewport: {area}")
                        return
    
    print("ERROR: No 3D viewport found!")
    _is_active = False

def stop_test():
    """Stop the test progress bar"""
    global _draw_handler, _is_active
    
    if not _is_active:
        print("Test not running")
        return
    
    _is_active = False
    
    # Remove draw handler
    if _draw_handler:
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    for space in area.spaces:
                        if space.type == 'VIEW_3D':
                            try:
                                space.draw_handler_remove(_draw_handler, 'WINDOW')
                                area.tag_redraw()
                                print("Test progress bar stopped")
                            except Exception as e:
                                print(f"Error removing handler: {e}")
                            _draw_handler = None
                            return

def update_progress(value):
    """Update progress value (0-100)"""
    global _progress
    
    if not _is_active:
        print("Test not running. Start it first with start_test()")
        return
    
    _progress = max(0.0, min(100.0, float(value)))
    
    # Trigger redraw
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
    
    print(f"Progress updated to: {_progress}%")

def animate_test():
    """Animate progress from 0 to 100 over 5 seconds"""
    import time
    
    if not _is_active:
        print("Test not running. Start it first with start_test()")
        return
    
    print("Animating progress bar...")
    start_time = time.time()
    duration = 5.0  # 5 seconds
    
    def timer():
        global _progress
        elapsed = time.time() - start_time
        if elapsed >= duration:
            _progress = 100.0
            update_progress(100.0)
            print("Animation complete!")
            return None  # Stop timer
        else:
            _progress = (elapsed / duration) * 100.0
            update_progress(_progress)
            return 0.05  # Continue, update every 50ms
    
    bpy.app.timers.register(timer, first_interval=0.05)

# Quick test commands
print("=" * 60)
print("GPU Progress Bar Test Script")
print("=" * 60)
print("Available commands:")
print("  start_test()          - Start the progress bar")
print("  stop_test()           - Stop the progress bar")
print("  update_progress(50)   - Set progress to 50%")
print("  animate_test()        - Animate from 0% to 100% over 5 seconds")
print("=" * 60)
print("Example usage:")
print("  start_test()")
print("  animate_test()")
print("=" * 60)
