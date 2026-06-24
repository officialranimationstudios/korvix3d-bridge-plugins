"""
File Handlers for Korvix3D Blender Add-on
Handles file operations, format conversions, and validation
"""

import os
import bpy
import bmesh
import mathutils
import shutil
import re
from typing import List, Dict, Any, Optional
from pathlib import Path

class FileHandler:
    """Handles file operations for assets"""
    
    @staticmethod
    def export_selected_objects(file_path: str, format: str = 'BLEND') -> bool:
        """Export selected objects to file (source .blend only)"""
        try:
            if format != 'BLEND':
                return False
            bpy.ops.wm.save_as_mainfile(filepath=file_path, copy=True)
            return True
        except Exception as e:
            print(f"Export failed: {str(e)}")
            return False

    @staticmethod
    def export_scene(file_path: str, format: str = 'BLEND') -> bool:
        """Export entire scene to file (source .blend only)"""
        try:
            if format != 'BLEND':
                return False
            bpy.ops.wm.save_as_mainfile(filepath=file_path, copy=True)
            return True
        except Exception as e:
            print(f"Scene export failed: {str(e)}")
            return False

    @staticmethod
    def export_collection(collection_name: str, file_path: str, format: str = 'BLEND') -> bool:
        """Export collection to file"""
        try:
            # Select all objects in collection
            bpy.ops.object.select_all(action='DESELECT')
            
            collection = bpy.data.collections.get(collection_name)
            if not collection:
                return False
            
            for obj in collection.objects:
                obj.select_set(True)
            
            return FileHandler.export_selected_objects(file_path, format)
        except Exception as e:
            print(f"Collection export failed: {str(e)}")
            return False
    
    @staticmethod
    def import_asset(file_path: str, merge_mode: str = 'APPEND') -> bool:
        """Import asset from file (source .blend only)"""
        try:
            file_ext = Path(file_path).suffix.lower()
            if file_ext != '.blend':
                return False
            if merge_mode == 'APPEND':
                bpy.ops.wm.append(filepath=file_path)
            else:
                bpy.ops.wm.open_mainfile(filepath=file_path)
            return True
        except Exception as e:
            print(f"Import failed: {str(e)}")
            return False
    
    @staticmethod
    def get_asset_metadata() -> Dict[str, Any]:
        """Extract metadata from current scene"""
        metadata = {
            'objects': len(bpy.data.objects),
            'meshes': len(bpy.data.meshes),
            'materials': len(bpy.data.materials),
            'textures': len(bpy.data.textures),
            'images': len(bpy.data.images),
            'collections': len(bpy.data.collections),
            'scenes': len(bpy.data.scenes),
            'blender_version': bpy.app.version_string,
            'file_size': 0  # Will be calculated when saving
        }
        
        # Get selected objects info
        selected_objects = [obj for obj in bpy.context.selected_objects]
        metadata['selected_objects'] = len(selected_objects)
        
        if selected_objects:
            metadata['selected_object_names'] = [obj.name for obj in selected_objects]
        
        return metadata
    
    @staticmethod
    def get_selected_objects_metadata(objects: List[bpy.types.Object]) -> Dict[str, Any]:
        """Collect detailed mesh statistics from selected objects"""
        total_vertices = 0
        total_faces = 0
        total_triangles = 0
        total_edges = 0
        object_count = len(objects)
        mesh_count = 0
        
        # Track unique materials and textures/images used by selected objects
        materials_used = set()
        images_used = set()
        texture_formats = set()
        texture_resolutions = []
        color_spaces = set()
        total_texture_bytes = 0
        
        # Bounding box
        bounds_min = None
        bounds_max = None
        
        # Animation data
        has_animation = False
        frame_start = None
        frame_end = None
        fps = bpy.context.scene.render.fps if bpy.context.scene else None
        
        # Skeleton/rigging
        has_skeleton = False
        bone_count = 0
        
        # Morph targets (shape keys)
        has_morph_targets = False
        morph_target_count = 0
        
        # Instances
        has_instances = False

        # UV maps
        uv_channel_counts = []
        meshes_with_uvs = 0
        total_mesh_objects = 0

        # Process all objects
        for obj in objects:
            # Calculate bounding box
            if obj.type == 'MESH' and obj.data:
                # Get world matrix for accurate bounds
                world_matrix = obj.matrix_world
                mesh = obj.data
                
                # Get bounding box corners in world space
                bbox_corners = [world_matrix @ mathutils.Vector(corner) for corner in obj.bound_box]
                
                if bbox_corners:
                    obj_min = [min(c[i] for c in bbox_corners) for i in range(3)]
                    obj_max = [max(c[i] for c in bbox_corners) for i in range(3)]
                    
                    if bounds_min is None:
                        bounds_min = obj_min
                        bounds_max = obj_max
                    else:
                        bounds_min = [min(bounds_min[i], obj_min[i]) for i in range(3)]
                        bounds_max = [max(bounds_max[i], obj_max[i]) for i in range(3)]
            
            # Process mesh objects
            if obj.type == 'MESH' and obj.data:
                mesh_count += 1
                total_mesh_objects += 1
                mesh = obj.data

                # UV map tracking
                uv_count = len(mesh.uv_layers)
                uv_channel_counts.append(uv_count)
                if uv_count > 0:
                    meshes_with_uvs += 1

                # Get mesh data
                try:
                    # Create bmesh from mesh
                    bm = bmesh.new()
                    bm.from_mesh(mesh)
                    
                    total_vertices += len(bm.verts)
                    total_faces += len(bm.faces)
                    total_edges += len(bm.edges)
                    
                    # Count triangles (faces can be quads or ngons)
                    for face in bm.faces:
                        total_triangles += len(face.verts) - 2  # Triangulate: n-gon = n-2 triangles
                    
                    bm.free()
                except Exception as e:
                    # Fallback to direct mesh data if bmesh fails
                    print(f"Warning: Could not use bmesh for {obj.name}: {e}")
                    total_vertices += len(mesh.vertices)
                    total_faces += len(mesh.polygons)
                    total_edges += len(mesh.edges)
                    # Estimate triangles (assume quads = 2 triangles)
                    total_triangles += len(mesh.polygons) * 2  # Rough estimate
                
                # Check for shape keys (morph targets)
                if mesh.shape_keys:
                    has_morph_targets = True
                    morph_target_count += len(mesh.shape_keys.key_blocks) - 1  # Exclude Basis
                
                # Collect materials used by this object
                if obj.material_slots:
                    for slot in obj.material_slots:
                        if slot.material:
                            materials_used.add(slot.material.name)
                            
                            # Check material for textures/images
                            mat = slot.material
                            if mat.use_nodes:
                                for node in mat.node_tree.nodes:
                                    # Check for image textures
                                    if node.type == 'TEX_IMAGE' and node.image:
                                        img = node.image
                                        images_used.add(img.name)
                                        
                                        # Get texture format
                                        if img.file_format:
                                            texture_formats.add(img.file_format)
                                        
                                        # Get texture resolution
                                        if img.size[0] > 0 and img.size[1] > 0:
                                            texture_resolutions.append(max(img.size[0], img.size[1]))
                                        
                                        # Get color space
                                        if hasattr(img, 'colorspace_settings') and img.colorspace_settings.name:
                                            color_spaces.add(img.colorspace_settings.name)
                                        
                                        # Estimate texture size (rough)
                                        if img.size[0] > 0 and img.size[1] > 0:
                                            # Rough estimate: width * height * 4 bytes (RGBA)
                                            estimated_bytes = img.size[0] * img.size[1] * 4
                                            total_texture_bytes += estimated_bytes
            
            # Check for armature (skeleton)
            if obj.type == 'ARMATURE' and obj.data:
                has_skeleton = True
                bone_count += len(obj.data.bones)
            
            # Check if object has animation
            if obj.animation_data and obj.animation_data.action:
                has_animation = True
                action = obj.animation_data.action
                if action.frame_range:
                    if frame_start is None or action.frame_range[0] < frame_start:
                        frame_start = action.frame_range[0]
                    if frame_end is None or action.frame_range[1] > frame_end:
                        frame_end = action.frame_range[1]
            
            # Check for instances (linked duplicates)
            if obj.instance_type != 'NONE':
                has_instances = True
        
        # Calculate dimensions from bounding box
        dimensions = None
        if bounds_min and bounds_max:
            dimensions = [
                bounds_max[0] - bounds_min[0],  # width (x)
                bounds_max[1] - bounds_min[1],  # height (y)
                bounds_max[2] - bounds_min[2]   # depth (z)
            ]
        
        # Calculate animation duration
        duration = None
        if frame_start is not None and frame_end is not None and fps:
            duration = (frame_end - frame_start) / fps
        
        # UV coverage
        has_uv_maps = (total_mesh_objects > 0 and meshes_with_uvs == total_mesh_objects)
        uv_channel_count = max(uv_channel_counts) if uv_channel_counts else 0

        # Polygon density: faces per cubic meter of bounding volume
        polygon_density = None
        if total_faces > 0 and dimensions:
            vol = dimensions[0] * dimensions[1] * dimensions[2]
            if vol > 0:
                polygon_density = round(total_faces / vol, 2)

        metadata = {
            'vertex_count': total_vertices,
            'face_count': total_faces,
            'triangle_count': total_triangles,
            'edge_count': total_edges,
            'object_count': object_count,
            'mesh_count': mesh_count,
            'material_count': len(materials_used),
            'texture_count': len(images_used),
            'has_materials': len(materials_used) > 0,
            'has_uv_maps': has_uv_maps,
            'uv_channel_count': uv_channel_count,
            'materials': list(materials_used),
            'textures': list(images_used),
            'bounds_min': bounds_min,
            'bounds_max': bounds_max,
            'dimensions': dimensions,
            'has_animation': has_animation,
            'has_skeleton': has_skeleton,
            'has_morph_targets': has_morph_targets,
            'has_instances': has_instances,
        }

        if polygon_density is not None:
            metadata['polygon_density'] = polygon_density
        
        # Add optional fields only if they have values
        if bone_count > 0:
            metadata['bone_count'] = bone_count
        if morph_target_count > 0:
            metadata['morph_target_count'] = morph_target_count
        if frame_start is not None and frame_end is not None:
            metadata['frame_range'] = [frame_start, frame_end]
        if fps:
            metadata['fps'] = fps
        if duration:
            metadata['duration'] = duration
        if texture_formats:
            metadata['texture_formats'] = list(texture_formats)
        if texture_resolutions:
            metadata['max_texture_res'] = max(texture_resolutions)
        if color_spaces:
            metadata['color_spaces'] = list(color_spaces)
        if total_texture_bytes > 0:
            metadata['total_texture_bytes'] = total_texture_bytes
        
        # Add scene info
        scene = bpy.context.scene
        if scene:
            if scene.unit_settings.system != 'NONE':
                metadata['units'] = scene.unit_settings.system
            if hasattr(scene, 'up_axis'):
                metadata['up_axis'] = scene.up_axis
        
        return metadata

    # -----------------------------
    # Texture staging (export)
    # -----------------------------

    @staticmethod
    def _clean_filename(name: str) -> str:
        """Generate a filesystem-safe filename stem."""
        try:
            # Blender provides a nice sanitizer
            stem = bpy.path.clean_name(name)
        except Exception:
            stem = re.sub(r'[^A-Za-z0-9._-]+', '_', name).strip('_')
        return stem or "texture"

    @staticmethod
    def _unique_path(dest_dir: str, filename: str) -> str:
        """Create a non-colliding destination path."""
        base = Path(dest_dir)
        candidate = base / filename
        if not candidate.exists():
            return str(candidate)

        stem = candidate.stem
        suffix = candidate.suffix
        for i in range(1, 10_000):
            candidate_i = base / f"{stem}_{i}{suffix}"
            if not candidate_i.exists():
                return str(candidate_i)
        # Extremely unlikely; fall back to overwrite last candidate
        return str(candidate)

    @staticmethod
    def _default_save_format(image: bpy.types.Image) -> tuple[str, str]:
        """Return (file_format, extension) for saving non-file images."""
        # Preserve alpha by default (PNG). Keep float data as EXR.
        is_float = False
        try:
            is_float = bool(getattr(image, "is_float", False))
        except Exception:
            is_float = False

        if is_float:
            return ("OPEN_EXR", ".exr")
        return ("PNG", ".png")

    @staticmethod
    def collect_images_from_objects(objects: List[bpy.types.Object]) -> List[bpy.types.Image]:
        """Collect unique image datablocks referenced by materials on the given objects."""
        images: set[bpy.types.Image] = set()

        def walk_tree(node_tree, visited_trees: set[int]):
            if not node_tree:
                return
            tree_id = id(node_tree)
            if tree_id in visited_trees:
                return
            visited_trees.add(tree_id)

            for node in node_tree.nodes:
                ntype = getattr(node, "type", None)
                if ntype == 'TEX_IMAGE':
                    img = getattr(node, "image", None)
                    if img:
                        images.add(img)
                elif ntype == 'GROUP':
                    # Recurse into node groups (common in production materials)
                    try:
                        walk_tree(getattr(node, "node_tree", None), visited_trees)
                    except Exception:
                        pass

        for obj in objects:
            if not getattr(obj, "material_slots", None):
                continue

            for slot in obj.material_slots:
                mat = getattr(slot, "material", None)
                if not mat or not getattr(mat, "use_nodes", False) or not mat.node_tree:
                    continue
                walk_tree(mat.node_tree, set())

        return list(images)

    @staticmethod
    def preflight_texture_issues(objects: List[bpy.types.Object], max_list: int = 8) -> Dict[str, Any]:
        """
        Inspect referenced textures and return a small summary of potential issues.

        This does NOT modify the scene and is safe to call from UI.
        """
        result = {
            "missing": [],  # list of short strings
            "missing_count": 0,
            "embedded_count": 0,   # packed images
            "generated_count": 0,  # generated images
            "udim_missing_count": 0,
        }

        images = FileHandler.collect_images_from_objects(objects)

        for img in images:
            try:
                # UDIM / tiled images
                if getattr(img, "source", None) == 'TILED' and hasattr(img, "tiles") and len(img.tiles) > 0:
                    for tile in img.tiles:
                        tile_path = getattr(tile, "filepath", "") or ""
                        if not tile_path:
                            continue
                        abs_tile_path = bpy.path.abspath(tile_path)
                        if not abs_tile_path or not os.path.exists(abs_tile_path):
                            result["udim_missing_count"] += 1
                            if len(result["missing"]) < max_list:
                                result["missing"].append(f"Missing UDIM tile for '{img.name}': {os.path.basename(abs_tile_path or tile_path)}")
                    continue

                # Packed / embedded images
                if getattr(img, "packed_file", None) is not None:
                    result["embedded_count"] += 1
                    continue

                # Generated images
                if getattr(img, "source", None) == 'GENERATED':
                    result["generated_count"] += 1
                    continue

                # File-backed images
                abs_path = ""
                try:
                    abs_path = bpy.path.abspath(getattr(img, "filepath", "")) or ""
                except Exception:
                    abs_path = ""

                if abs_path and os.path.exists(abs_path):
                    continue

                # Missing / unresolved
                result["missing_count"] += 1
                if len(result["missing"]) < max_list:
                    result["missing"].append(f"Missing texture for '{img.name}'")
            except Exception:
                # Ignore per-image issues (preflight must not crash)
                continue

        # Normalize missing_count if we only tracked list count
        if result["missing_count"] < len(result["missing"]):
            result["missing_count"] = len(result["missing"])

        return result

    @staticmethod
    def _derive_udim_pattern_filename(tile_filename: str, tile_number: int) -> str:
        """Try to convert a tile filename (e.g. albedo_1001.png) into albedo_<UDIM>.png."""
        # Replace the first occurrence of the tile number with <UDIM>.
        n = str(tile_number)
        if n in tile_filename:
            return tile_filename.replace(n, "<UDIM>", 1)
        return tile_filename

    @staticmethod
    def _copy_file_best_effort(src: str, dest: str, warnings: List[str]):
        try:
            shutil.copy2(src, dest)
        except Exception as e:
            warnings.append(f"Failed to copy texture file '{src}' -> '{dest}': {e}")

    @staticmethod
    def ensure_textures_folder_is_populated(objects: List[bpy.types.Object], textures_folder: str) -> Dict[str, Any]:
        """
        Copy/extract referenced textures into `textures_folder` and temporarily
        remap image filepaths to point to those copies for portable export.

        Returns a dict that must be passed to `restore_textures_after_export`.
        """
        os.makedirs(textures_folder, exist_ok=True)

        stage = {
            "restores": [],  # list of dicts: {image, filepath, filepath_raw, file_format}
            "warnings": [],  # list of strings
            "copied_files": [],  # list of destination file paths
        }

        images = FileHandler.collect_images_from_objects(objects)

        for img in images:
            # Record original state so we can restore it after export (do not dirty user files permanently).
            restore_entry = {
                "image": img,
                "filepath": getattr(img, "filepath", ""),
                "filepath_raw": getattr(img, "filepath_raw", ""),
                "file_format": getattr(img, "file_format", ""),
            }
            stage["restores"].append(restore_entry)

            try:
                # UDIM / Tiled images
                if getattr(img, "source", None) == 'TILED' and hasattr(img, "tiles") and len(img.tiles) > 0:
                    first_tile_filename = None
                    first_tile_number = None

                    for tile in img.tiles:
                        tile_path = getattr(tile, "filepath", "")
                        if not tile_path:
                            continue
                        abs_tile_path = bpy.path.abspath(tile_path)
                        if not abs_tile_path or not os.path.exists(abs_tile_path):
                            stage["warnings"].append(f"UDIM tile not found on disk for '{img.name}': {abs_tile_path or tile_path}")
                            continue

                        tile_filename = os.path.basename(abs_tile_path)
                        if first_tile_filename is None:
                            first_tile_filename = tile_filename
                            first_tile_number = int(getattr(tile, "number", 0) or 0)

                        dest_path = FileHandler._unique_path(textures_folder, tile_filename)
                        FileHandler._copy_file_best_effort(abs_tile_path, dest_path, stage["warnings"])
                        stage["copied_files"].append(dest_path)

                    # Remap UDIM pattern if possible (best effort)
                    if first_tile_filename:
                        # Prefer preserving <UDIM> token if already present
                        original_basename = os.path.basename(bpy.path.abspath(getattr(img, "filepath", "")) or "")
                        if "<UDIM>" in original_basename:
                            pattern_filename = original_basename
                        else:
                            pattern_filename = FileHandler._derive_udim_pattern_filename(
                                first_tile_filename, first_tile_number or 1001
                            )

                        pattern_path = os.path.abspath(os.path.join(textures_folder, pattern_filename))
                        img.filepath = pattern_path
                        try:
                            img.filepath_raw = pattern_path
                        except Exception:
                            pass
                    continue

                # Regular images (single file)
                abs_path = ""
                try:
                    abs_path = bpy.path.abspath(getattr(img, "filepath", ""))
                except Exception:
                    abs_path = ""

                if abs_path and os.path.exists(abs_path):
                    # Copy as-is to preserve alpha and exact encoding.
                    src_filename = os.path.basename(abs_path)
                    dest_path = FileHandler._unique_path(textures_folder, src_filename)
                    FileHandler._copy_file_best_effort(abs_path, dest_path, stage["warnings"])
                    stage["copied_files"].append(dest_path)

                    # Remap image path to the copied file so exporter can write portable references.
                    img.filepath = os.path.abspath(dest_path)
                    try:
                        img.filepath_raw = os.path.abspath(dest_path)
                    except Exception:
                        pass
                    continue

                # Packed/generated/non-file images: save a lossless copy to textures folder.
                if getattr(img, "packed_file", None) is not None or getattr(img, "source", None) in {'GENERATED'} or not abs_path:
                    fmt, ext = FileHandler._default_save_format(img)
                    filename = f"{FileHandler._clean_filename(img.name)}{ext}"
                    dest_path = FileHandler._unique_path(textures_folder, filename)

                    try:
                        try:
                            img.file_format = fmt
                        except Exception:
                            pass
                        try:
                            img.filepath_raw = os.path.abspath(dest_path)
                        except Exception:
                            pass
                        # Some image types may not support save(); best-effort only.
                        img.save()
                        stage["copied_files"].append(dest_path)

                        img.filepath = os.path.abspath(dest_path)
                        try:
                            img.filepath_raw = os.path.abspath(dest_path)
                        except Exception:
                            pass
                    except Exception as e:
                        stage["warnings"].append(f"Failed to save embedded/generated image '{img.name}' to textures folder: {e}")
                    continue

                # If we reach here, we couldn't locate/copy/save the texture.
                stage["warnings"].append(f"Texture for image '{img.name}' could not be copied (no valid path).")
            except Exception as e:
                stage["warnings"].append(f"Unexpected texture staging error for '{getattr(img, 'name', 'unknown')}': {e}")

        return stage

    @staticmethod
    def restore_textures_after_export(stage: Dict[str, Any]):
        """Restore image filepaths/formats after `ensure_textures_folder_is_populated`."""
        if not stage or "restores" not in stage:
            return

        for entry in stage.get("restores", []):
            img = entry.get("image")
            if not img:
                continue
            try:
                img.filepath = entry.get("filepath", "")
            except Exception:
                pass
            try:
                img.filepath_raw = entry.get("filepath_raw", "")
            except Exception:
                pass
            try:
                if entry.get("file_format"):
                    img.file_format = entry.get("file_format")
            except Exception:
                pass
    
    @staticmethod
    def validate_file(file_path: str) -> Dict[str, Any]:
        """Validate file before upload"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'file_size': 0,
            'file_type': ''
        }
        
        try:
            if not os.path.exists(file_path):
                result['valid'] = False
                result['errors'].append("File does not exist")
                return result
            
            file_size = os.path.getsize(file_path)
            result['file_size'] = file_size
            
            # Check file size limits
            max_size = 500 * 1024 * 1024  # 500MB
            if file_size > max_size:
                result['warnings'].append(f"File size ({file_size / 1024 / 1024:.1f}MB) exceeds recommended limit")
            
            # Check file extension
            file_ext = Path(file_path).suffix.lower()
            result['file_type'] = file_ext
            
            supported_formats = ['.blend']
            if file_ext not in supported_formats:
                result['valid'] = False
                result['errors'].append(f"Unsupported file format: {file_ext}")
            
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Validation error: {str(e)}")
        
        return result
    
    @staticmethod
    def create_temp_file(prefix: str = 'korvix_', suffix: str = '.blend') -> str:
        """Create temporary file for operations"""
        import tempfile
        temp_dir = tempfile.gettempdir()
        temp_file = tempfile.NamedTemporaryFile(
            prefix=prefix, 
            suffix=suffix, 
            dir=temp_dir, 
            delete=False
        )
        temp_file.close()
        return temp_file.name
    
    @staticmethod
    def cleanup_temp_file(file_path: str):
        """Clean up temporary file"""
        try:
            if os.path.exists(file_path):
                os.unlink(file_path)
        except Exception as e:
            print(f"Failed to cleanup temp file: {str(e)}")




