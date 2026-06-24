"""
Export operators for Korvix3D Blender Add-on
Handles asset export operations to Korvix3D software
"""

import bpy
import os
import time
import uuid
from bpy.types import Operator
from bpy.props import StringProperty, BoolProperty, PointerProperty
from ..core.bridge_manager import bridge_manager
from ..core.error_handler import ErrorHandler
from ..utils.file_handlers import FileHandler
from ..ui.progress_overlay import ProgressOverlay

class KORVIX_OT_export_selected(Operator):
    """Export selected objects to Korvix3D software"""
    bl_idname = "korvix.export_selected"
    bl_label = "Export Selected"
    bl_description = "Export selected objects to Korvix3D software"
    bl_options = {'REGISTER', 'UNDO'}

    asset_name: StringProperty(
        name="Asset Name",
        description="Name for the exported asset",
        default=""
    )

    export_lods: BoolProperty(
        name="Export with LODs",
        description="Include Level of Detail variants",
        default=False
    )

    lod1_object: StringProperty(
        name="LOD1 (Mid)",
        description="Object to use as LOD1 (medium detail)",
        default=""
    )

    lod2_object: StringProperty(
        name="LOD2 (Low)",
        description="Object to use as LOD2 (low detail)",
        default=""
    )

    lod3_object: StringProperty(
        name="LOD3 (Lowest)",
        description="Object to use as LOD3 (lowest detail)",
        default=""
    )

    def _set_export_progress(self, context, status: str | None = None, progress: float | None = None):
        try:
            if not hasattr(context.scene, 'korvix'):
                return
            korvix = context.scene.korvix
            
            # Track previous status to detect changes
            previous_status = korvix.export_status if hasattr(korvix, 'export_status') else 'IDLE'
            
            if status is not None:
                korvix.export_status = status
                
                # Handle status changes for overlay
                if status == 'EXPORTING' and previous_status != 'EXPORTING':
                    # Start overlay when export begins
                    asset_name = getattr(self, 'asset_name', None)
                    if not asset_name or not asset_name.strip():
                        asset_name = 'Asset'
                    operation_name = f"Exporting {asset_name}..."
                    ProgressOverlay.start(operation_name)
                elif status in ('SUCCESS', 'ERROR') and previous_status == 'EXPORTING':
                    # Update to 100% with completion message and schedule delayed stop (5 seconds)
                    if status == 'SUCCESS':
                        ProgressOverlay.update(100.0, operation_name="Export completed!")
                    else:
                        ProgressOverlay.update(100.0, operation_name="Export failed!")
                    # Stop overlay after 5 seconds
                    ProgressOverlay.stop(immediate=False)
            
            if progress is not None:
                korvix.export_progress = float(progress)
                # Update overlay progress
                if korvix.export_status == 'EXPORTING':
                    ProgressOverlay.update(float(progress))
        except Exception as e:
            # Silently handle errors to avoid breaking export
            pass

    def _compute_preflight(self, context, selected_objects):
        warnings = []
        info = {}

        try:
            metadata = FileHandler.get_selected_objects_metadata(selected_objects)
        except Exception:
            metadata = {}

        # For native .blend export, we preserve everything as-is, so different metrics
        faces = int(metadata.get('face_count') or 0)
        tri = int(metadata.get('triangle_count') or 0)
        tex_count = int(metadata.get('texture_count') or 0)
        max_tex = int(metadata.get('max_texture_res') or 0)
        total_tex_bytes = int(metadata.get('total_texture_bytes') or 0)

        # For native .blend format, show face count (not triangle count)
        # This is what users see in Blender
        info["faces"] = faces
        info["textures"] = tex_count
        if max_tex:
            info["max_texture_res"] = max_tex

        # For native .blend export, we don't need most warnings since Blender preserves everything
        # Only show warnings for things that might cause issues regardless of format
        
        # Heuristic budget warnings (not hard limits) - only for very high counts
        if faces >= 1_000_000:
            warnings.append(f"High face count: {faces:,} (file may be large).")
        if max_tex >= 8192:
            warnings.append(f"Very large textures detected (max: {max_tex}px).")
        if total_tex_bytes >= 1024 * 1024 * 1024:
            warnings.append("Very large total texture memory detected (may be heavy on weaker machines).")

        # Missing textures - still relevant for native format
        try:
            tex_issues = FileHandler.preflight_texture_issues(selected_objects)
            if tex_issues.get("missing_count", 0) > 0:
                warnings.append(f"Missing texture files detected: {tex_issues['missing_count']}.")
            if tex_issues.get("udim_missing_count", 0) > 0:
                warnings.append(f"Missing UDIM tile files detected: {tex_issues['udim_missing_count']}.")
            # Note: embedded/generated images are fine for native format - they'll be packed
        except Exception:
            pass

        return warnings, info

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = False
        layout.use_property_decorate = False

        col = layout.column()
        col.prop(self, "asset_name")

        # Show selection info
        selected_objects = [obj for obj in context.selected_objects]
        if len(selected_objects) > 1:
            box = col.box()
            box.label(text=f"Exporting {len(selected_objects)} objects", icon='OUTLINER_OB_GROUP_INSTANCE')
            # Check for hierarchies
            has_armature = any(obj.type == 'ARMATURE' for obj in selected_objects)
            has_mesh_with_armature = any(
                obj.type == 'MESH' and any(mod.type == 'ARMATURE' for mod in obj.modifiers)
                for obj in selected_objects
            )
            if has_armature or has_mesh_with_armature:
                box.label(text="Including armatures/rigs", icon='ARMATURE_DATA')

        warnings = getattr(self, "_preflight_warnings", None) or []
        info = getattr(self, "_preflight_info", None) or {}

        if info:
            box = layout.box()
            box.label(text="Preflight Summary", icon='INFO')
            if "faces" in info:
                box.label(text=f"Faces: {info['faces']:,}")
            elif "triangles" in info:
                # Fallback for other formats
                box.label(text=f"Triangles: {info['triangles']:,}")
            if "textures" in info:
                box.label(text=f"Textures referenced: {info['textures']}")
            if "max_texture_res" in info:
                box.label(text=f"Max texture resolution: {info['max_texture_res']}px")

        if warnings:
            box = col.box()
            box.alert = True
            box.label(text="Preflight Warnings (review before exporting)", icon='ERROR')
            for w in warnings[:8]:
                # Wrap long text by splitting into multiple lines
                if len(w) > 70:
                    words = w.split()
                    line = ""
                    for word in words:
                        if len(line) + len(word) + 1 <= 70:
                            line += word + " "
                        else:
                            if line:
                                box.label(text=line.strip())
                            line = word + " "
                    if line:
                        box.label(text=line.strip())
                else:
                    box.label(text=w)
            if len(warnings) > 8:
                box.label(text=f"...and {len(warnings) - 8} more")

        # LOD section
        col.separator()
        lod_box = col.box()
        lod_box.label(text="Level of Detail (LOD)", icon='MOD_DECIM')
        lod_box.prop(self, "export_lods")

        if self.export_lods:
            lod_box.label(text="LOD0 = Primary selection (highest detail)", icon='CHECKMARK')
            lod_box.separator(factor=0.5)
            lod_box.prop_search(self, "lod1_object", context.scene, "objects", text="LOD1 (Mid)")
            lod_box.prop_search(self, "lod2_object", context.scene, "objects", text="LOD2 (Low)")
            lod_box.prop_search(self, "lod3_object", context.scene, "objects", text="LOD3 (Lowest)")

    def execute(self, context):
        if not bridge_manager.is_running:
            self.report({'ERROR'}, "Bridge not running. Please check connection.")
            return {'CANCELLED'}

        selected_objects = [obj for obj in context.selected_objects]
        if not selected_objects:
            self.report({'ERROR'}, "No objects selected")
            return {'CANCELLED'}

        # Generate asset name if not provided
        if not self.asset_name:
            if len(selected_objects) == 1:
                self.asset_name = selected_objects[0].name
            else:
                self.asset_name = f"selection_{len(selected_objects)}_objects"

        # Export (Native Blender .blend)
        try:
            # Start progress
            self._set_export_progress(context, status='EXPORTING', progress=0.0)

            # Generate unique asset ID for folder structure
            asset_id = str(uuid.uuid4())
            
            # Collect metadata from selected objects before export
            self._set_export_progress(context, progress=5.0)
            metadata = FileHandler.get_selected_objects_metadata(selected_objects)
            self._set_export_progress(context, progress=12.0)
            
            file_path = self.export_to_blend(context, selected_objects, asset_id)
            if file_path:
                # Export LOD files if enabled
                lod_data = []
                if self.export_lods:
                    lod_data = self._export_lods(context, asset_id, file_path)

                # Send message to software (include asset_id and metadata in message)
                self._set_export_progress(context, progress=95.0)
                bridge_manager.send_export_message(self.asset_name, file_path, asset_id, metadata, lod_data=lod_data)
                self._set_export_progress(context, status='SUCCESS', progress=100.0)
                try:
                    if hasattr(context.scene, 'korvix'):
                        context.scene.korvix.last_export_time = time.time()
                except Exception:
                    pass
                self.report({'INFO'}, f"Exported {self.asset_name} to Korvix3D")
                return {'FINISHED'}
            else:
                self._set_export_progress(context, status='ERROR', progress=0.0)
                self.report({'ERROR'}, "Export failed")
                return {'CANCELLED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Export failed: {str(e)}")
            self._set_export_progress(context, status='ERROR')
            self.report({'ERROR'}, f"Export failed: {str(e)}")
            return {'CANCELLED'}

    def _export_lods(self, context, asset_id, primary_file_path):
        """Export LOD objects as separate .blend files alongside the primary asset."""
        lod_data = []
        asset_folder = os.path.dirname(primary_file_path)
        lods_folder = os.path.join(asset_folder, "lods")

        lod_entries = [
            (1, self.lod1_object),
            (2, self.lod2_object),
            (3, self.lod3_object),
        ]

        active_lods = [(level, name) for level, name in lod_entries if name and name in bpy.data.objects]
        if not active_lods:
            return lod_data

        os.makedirs(lods_folder, exist_ok=True)

        for level, obj_name in active_lods:
            try:
                obj = bpy.data.objects[obj_name]
                # Collect mesh stats
                mesh_data = obj.data if obj.type == 'MESH' else None
                tri_count = None
                vert_count = None
                if mesh_data:
                    import bmesh
                    bm = bmesh.new()
                    bm.from_mesh(mesh_data)
                    bmesh.ops.triangulate(bm, faces=bm.faces)
                    tri_count = len(bm.faces)
                    vert_count = len(bm.verts)
                    bm.free()

                # Export this object as a separate .blend
                safe_name = "".join(c for c in self.asset_name if c.isalnum() or c in (' ', '-', '_')).strip().replace(' ', '_') or "asset"
                lod_filename = f"{safe_name}_LOD{level}.blend"
                lod_path = os.path.join(lods_folder, lod_filename)

                # Select only the LOD object (and its children/armature if any)
                bpy.ops.object.select_all(action='DESELECT')
                obj.select_set(True)
                # Also select children
                for child in obj.children_recursive:
                    child.select_set(True)
                # Select armature if mesh has one
                if obj.type == 'MESH':
                    for mod in obj.modifiers:
                        if mod.type == 'ARMATURE' and mod.object:
                            mod.object.select_set(True)

                normalized_lod_path = lod_path.replace('\\', '/')
                bpy.ops.wm.save_as_mainfile(
                    filepath=normalized_lod_path,
                    check_existing=False,
                    compress=True,
                    copy=True
                )

                if os.path.exists(lod_path):
                    lod_data.append({
                        "level": level,
                        "file_path": lod_path,
                        "file_name": lod_filename,
                        "object_name": obj_name,
                        "triangle_count": tri_count,
                        "vertex_count": vert_count,
                        "file_size": os.path.getsize(lod_path),
                    })
                    print(f"[Korvix3D] Exported LOD{level}: {lod_path} ({tri_count} tris)")
                else:
                    print(f"[Korvix3D] Warning: LOD{level} file not created at {lod_path}")
            except Exception as e:
                print(f"[Korvix3D] Warning: Failed to export LOD{level} ({obj_name}): {e}")

        return lod_data

    def export_to_blend(self, context, objects, asset_id):
        """Export selected objects to native Blender .blend format"""
        if not bridge_manager.shared_folder:
            ErrorHandler().handle_error("Shared folder not set in bridge manager")
            return None

        # Use os.path.join for proper path construction across platforms
        # Structure: {shared_folder}/blender/{version}/exports/{asset_id}/
        base_export_path = os.path.join(
            bridge_manager.shared_folder,
            "blender",
            bridge_manager.blender_version,
            "exports"
        )
        asset_folder = os.path.join(base_export_path, asset_id)
        textures_folder = os.path.join(asset_folder, "textures")
        
        # Create folders with explicit error handling
        try:
            os.makedirs(asset_folder, exist_ok=True)
            os.makedirs(textures_folder, exist_ok=True)
            print(f"Created asset folder: {asset_folder}")
            print(f"Created textures folder: {textures_folder}")
            self._set_export_progress(context, progress=18.0)
        except Exception as e:
            error_msg = f"Failed to create export folders: {str(e)}"
            ErrorHandler().handle_error(error_msg)
            raise Exception(error_msg)

        # Verify folders were created
        if not os.path.exists(asset_folder):
            error_msg = f"Asset folder was not created: {asset_folder}"
            ErrorHandler().handle_error(error_msg)
            raise Exception(error_msg)

        # Clean asset name for filename (remove invalid characters)
        safe_asset_name = "".join(c for c in self.asset_name if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_asset_name = safe_asset_name.replace(' ', '_')
        if not safe_asset_name:
            safe_asset_name = "asset"
        
        # Blender file path: exports/{asset_id}/{asset_name}.blend
        file_path = os.path.join(asset_folder, f"{safe_asset_name}.blend")
        
        # Convert to absolute path to ensure we're using the correct location
        file_path = os.path.abspath(file_path)
        asset_folder = os.path.abspath(asset_folder)
        
        print(f"Exporting to: {file_path}")
        print(f"Asset folder (absolute): {asset_folder}")
        print(f"Asset ID: {asset_id}")
        print(f"File path normalized: {os.path.normpath(file_path)}")

        # Write message.json NOW — before saving the .blend file — so that the
        # desktop file-watcher always finds asset_name when it detects the .blend file.
        # (The watcher requires message.json to be present before it emits an event.)
        try:
            preliminary_message = {
                "type": "export_ready",
                "file_path": file_path,
                "asset_name": self.asset_name,
                "asset_id": asset_id,
                "instance_id": bridge_manager.instance_id,
                "source_software": "blender",
                "file_format": ".blend",
                "is_native": True,
                "blender_version": bridge_manager.blender_version,
                "timestamp": time.time(),
            }
            message_file_path = os.path.join(asset_folder, "message.json")
            bridge_manager._atomic_write_json(message_file_path, preliminary_message, indent=2)
            print(f"[Korvix3D] Pre-wrote message.json: {message_file_path}")
        except Exception as e:
            print(f"[Korvix3D] Warning: Failed to pre-write message.json: {e}")
        
        # Verify asset folder exists
        if not os.path.exists(asset_folder):
            error_msg = f"Asset folder does not exist: {asset_folder}"
            ErrorHandler().handle_error(error_msg)
            raise Exception(error_msg)
        
        # Verify asset folder is writable
        if not os.access(asset_folder, os.W_OK):
            error_msg = f"Asset folder is not writable: {asset_folder}"
            ErrorHandler().handle_error(error_msg)
            raise Exception(error_msg)

        # Select only the objects to export
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects:
            obj.select_set(True)
        self._set_export_progress(context, progress=25.0)

        # Stage/copy textures so the export is portable and will be packed into .kor3d.
        stage = None
        try:
            self._set_export_progress(context, progress=30.0)
            stage = FileHandler.ensure_textures_folder_is_populated(objects, textures_folder)
            for w in stage.get("warnings", []):
                print(f"[Korvix3D] Texture staging warning: {w}")
            self._set_export_progress(context, progress=45.0)
        except Exception as e:
            # Texture staging must never block export; log and continue.
            ErrorHandler().handle_error(f"Texture staging failed (continuing export): {e}")

        # Export to native Blender .blend format
        try:
            # Normalize path for Blender (use forward slashes which Blender prefers)
            normalized_filepath = file_path.replace('\\', '/')
            
            print(f"Exporting to native Blender format: {normalized_filepath}")
            print(f"Using Blender native .blend export")
            
            # Save current file path to restore later
            original_filepath = bpy.data.filepath
            
            # Pack all images into the blend file for portability
            # This ensures textures are embedded and the file is self-contained
            try:
                print(f"Packing images into blend file...")
                self._set_export_progress(context, progress=50.0)
                bpy.ops.file.pack_all()
                print(f"✓ Images packed successfully")
                self._set_export_progress(context, progress=58.0)
            except Exception as pack_error:
                # Packing failure shouldn't block export, but log it
                print(f"[Korvix3D] Warning: Failed to pack images: {pack_error}")
                ErrorHandler().handle_error(f"Image packing failed (continuing export): {pack_error}")
            
            # Detect render engine being used
            render_engine = context.scene.render.engine
            print(f"Detected render engine: {render_engine}")
            self._set_export_progress(context, progress=60.0)

            # Execute Blender save (saves entire scene as .blend file)
            # Note: This saves the full scene, preserving all materials, textures, and settings
            # Images are now packed into the file for portability
            try:
                print(f"Executing Blender save to: {normalized_filepath}")
                self._set_export_progress(context, progress=65.0)
                
                # Save as new blend file with packed images
                result = bpy.ops.wm.save_as_mainfile(
                    filepath=normalized_filepath,
                    check_existing=False,
                    compress=True,
                    copy=True  # Copy instead of moving (keeps original file intact)
                )
                print(f"Blender save operator returned: {result}")
                
                # Check if save operator returned an error
                if result != {'FINISHED'}:
                    error_msg = f"Blender save operator returned: {result}. Export may have failed."
                    ErrorHandler().handle_error(error_msg)
                    print(f"Warning: {error_msg}")
                    # Don't raise here - let file existence check handle it
            except RuntimeError as export_error:
                # RuntimeError is common for Blender operators
                error_str = str(export_error)
                if 'not found' in error_str.lower() or 'not available' in error_str.lower():
                    error_msg = f"Blender save operator not available: {error_str}\nPlease check Blender file permissions."
                else:
                    error_msg = f"Blender save operator raised RuntimeError: {error_str}"
                ErrorHandler().handle_error(error_msg)
                raise Exception(error_msg)
            except Exception as export_error:
                error_msg = f"Blender export operation failed: {str(export_error)}"
                ErrorHandler().handle_error(error_msg)
                raise Exception(error_msg)
            
            # Wait a moment for file system to sync (especially on Windows)
            import time
            time.sleep(0.2)  # Increased wait time for Windows file system
            
            # Try multiple times to check for file (Windows file system can be slow)
            # Check both normalized and original paths
            max_retries = 5
            file_exists = False
            checked_path = None
            for attempt in range(max_retries):
                # Check with original path (Windows backslashes)
                if os.path.exists(file_path):
                    file_exists = True
                    checked_path = file_path
                    break
                # Also check with normalized path (forward slashes)
                normalized_check = file_path.replace('\\', '/')
                if normalized_check != file_path and os.path.exists(normalized_check):
                    file_exists = True
                    checked_path = normalized_check
                    # Update file_path to match what was actually created
                    file_path = normalized_check
                    break
                time.sleep(0.1)
            
            if file_exists:
                print(f"File found at: {checked_path}")
                self._set_export_progress(context, progress=80.0)
            else:
                print(f"File still not found after {max_retries} attempts")
            
            # Verify file was created in the correct location
            if not os.path.exists(file_path):
                # Check if file was created in exports folder instead
                exports_folder = os.path.join(base_export_path)
                potential_path = os.path.join(exports_folder, f"{safe_asset_name}.blend")
                if os.path.exists(potential_path):
                    error_msg = f"Blend file was created in wrong location: {potential_path}\nExpected: {file_path}\nThis indicates the exporter ignored the folder path."
                    ErrorHandler().handle_error(error_msg)
                    raise Exception(error_msg)
                else:
                    # File doesn't exist at expected location or potential location
                    # Check for any .blend files in the asset folder
                    asset_folder_files = [f for f in os.listdir(asset_folder) if f.endswith('.blend')]
                    if asset_folder_files:
                        error_msg = f"Blend file was not created at expected path {file_path}, but found: {asset_folder_files}\nThis may indicate a filename mismatch."
                        ErrorHandler().handle_error(error_msg)
                        raise Exception(error_msg)
                    else:
                        error_msg = f"Blend file was not created at {file_path}\nExport operator may have failed silently. Check Blender console for errors."
                        ErrorHandler().handle_error(error_msg)
                        raise Exception(error_msg)
            
            # Verify file is in the asset_id folder (not directly in exports)
            file_dir = os.path.dirname(file_path)
            expected_dir = asset_folder
            if file_dir != expected_dir:
                error_msg = f"Blend file created in wrong directory!\nExpected: {expected_dir}\nActual: {file_dir}"
                ErrorHandler().handle_error(error_msg)
                raise Exception(error_msg)
            
            # Log successful export
            print(f"✓ Successfully exported Blender file to: {file_path}")
            print(f"✓ Asset folder: {asset_folder}")
            print(f"✓ Textures folder: {textures_folder}")
            self._set_export_progress(context, progress=82.0)

            # Auto-export GLB alongside .blend for web delivery
            glb_path = os.path.join(asset_folder, f"{safe_asset_name}.glb")
            try:
                bpy.ops.object.select_all(action='DESELECT')
                for obj in objects:
                    obj.select_set(True)

                bpy.ops.export_scene.gltf(
                    filepath=glb_path.replace('\\', '/'),
                    use_selection=True,
                    export_format='GLB',
                    export_apply_modifiers=True,
                    export_texcoords=True,
                    export_normals=True,
                    export_colors=True,
                    export_materials='EXPORT',
                    export_image_format='AUTO',
                )
                print(f"✓ Auto-exported GLB: {glb_path}")
            except Exception as glb_err:
                print(f"[Korvix3D] Warning: GLB auto-export failed (non-blocking): {glb_err}")

            self._set_export_progress(context, progress=90.0)

            return file_path
        except Exception as e:
            error_msg = f"Blender export failed: {str(e)}"
            ErrorHandler().handle_error(error_msg)
            raise Exception(error_msg)
        finally:
            # Always restore image paths so we don't dirty the user's scene.
            try:
                if stage:
                    FileHandler.restore_textures_after_export(stage)
            except Exception:
                pass

    def invoke(self, context, event):
        # Preflight warnings are shown in the dialog before exporting.
        selected_objects = [obj for obj in context.selected_objects]
        if selected_objects and not self.asset_name:
            if len(selected_objects) == 1:
                self.asset_name = selected_objects[0].name
            else:
                self.asset_name = f"selection_{len(selected_objects)}_objects"

        try:
            warnings, info = self._compute_preflight(context, selected_objects)
            self._preflight_warnings = warnings
            self._preflight_info = info
        except Exception:
            self._preflight_warnings = []
            self._preflight_info = {}

        # Set dialog width to avoid text clipping (width in pixels)
        return context.window_manager.invoke_props_dialog(self, width=550)

class KORVIX_OT_publish_glb(Operator):
    """Publish selected objects to Korvix3D as a validated GLB"""
    bl_idname = "korvix.publish_glb"
    bl_label = "Publish to Korvix3D"
    bl_description = "Export selected objects as GLB and publish to Korvix3D marketplace"
    bl_options = {'REGISTER'}

    asset_name: StringProperty(
        name="Asset Name",
        description="Name for the published asset",
        default=""
    )

    def _preflight_check(self, context):
        """Run pre-export checks. Returns list of error strings (empty = all pass)."""
        errors = []
        selected = [obj for obj in context.selected_objects if obj.type == 'MESH']

        if not selected:
            errors.append("No mesh objects selected. Select at least one mesh to publish.")
            return errors

        for obj in selected:
            mesh = obj.data

            # UV check
            if len(mesh.uv_layers) == 0:
                errors.append(f"'{obj.name}' has no UV map. Add a UV map before publishing.")

            # Material check
            has_mat = any(slot.material for slot in obj.material_slots)
            if not has_mat:
                errors.append(f"'{obj.name}' has no material assigned.")

            # Zero polygon check
            if len(mesh.polygons) == 0:
                errors.append(f"'{obj.name}' has zero polygons.")

            # Unapplied scale check (any axis deviates from 1.0 by more than 0.001)
            scale = obj.scale
            if any(abs(s - 1.0) > 0.001 for s in [scale.x, scale.y, scale.z]):
                errors.append(
                    f"'{obj.name}' has unapplied scale ({scale.x:.3f}, {scale.y:.3f}, {scale.z:.3f}). "
                    "Apply scale (Ctrl+A → Scale) before publishing."
                )

            # Missing texture paths
            if obj.data and hasattr(obj.data, 'materials'):
                for slot in obj.material_slots:
                    if slot.material and slot.material.use_nodes:
                        for node in slot.material.node_tree.nodes:
                            if node.type == 'TEX_IMAGE' and node.image:
                                img = node.image
                                if img.source == 'FILE' and not img.filepath and not img.packed_file:
                                    errors.append(
                                        f"'{obj.name}': texture '{img.name}' has no file path and is not packed."
                                    )

            # Geometry nodes warning (non-blocking but inform)
            has_geo_nodes = any(mod.type == 'NODES' for mod in obj.modifiers)
            if has_geo_nodes:
                errors.append(
                    f"'{obj.name}' has Geometry Nodes. Apply/realize them before publishing "
                    "(GLB does not support procedural geometry)."
                )

            # Linked library warning
            if obj.library or (obj.data and obj.data.library):
                errors.append(
                    f"'{obj.name}' is from a linked library. Make it local (Object → Relations → Make Local) before publishing."
                )

            # Particle systems warning
            if any(mod.type == 'PARTICLE_SYSTEM' for mod in obj.modifiers):
                errors.append(
                    f"'{obj.name}' has particle systems, which will not export to GLB. "
                    "Convert or remove them before publishing."
                )

        return errors

    def _export_glb(self, context, objects, asset_folder, safe_name):
        """Run Blender's native glTF exporter with enforced settings."""
        glb_path = os.path.join(asset_folder, f"{safe_name}.glb")
        normalized = glb_path.replace('\\', '/')

        # Deselect all, select only the target objects
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects:
            obj.select_set(True)
            # Also select armature modifiers so rigs export correctly
            for mod in obj.modifiers:
                if mod.type == 'ARMATURE' and mod.object:
                    mod.object.select_set(True)

        bpy.ops.export_scene.gltf(
            filepath=normalized,
            export_format='GLB',
            use_selection=True,
            export_apply=True,
            export_texcoords=True,
            export_normals=True,
            export_materials='EXPORT',
            export_image_format='AUTO',
            export_animations=True,
            export_skins=True,
            export_morph=True,
            export_cameras=False,
            export_lights=False,
        )

        return glb_path

    def _validate_glb(self, glb_path):
        """Post-export structural validation. Returns list of error strings."""
        errors = []

        if not os.path.exists(glb_path):
            errors.append("GLB file was not created.")
            return errors

        if os.path.getsize(glb_path) == 0:
            errors.append("GLB file is empty (0 bytes).")
            return errors

        # Structural check via pygltflib if available
        try:
            import sys
            libs_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'libs')
            if libs_path not in sys.path:
                sys.path.insert(0, libs_path)
            from pygltflib import GLTF2
            gltf = GLTF2().load(glb_path)

            if not gltf.meshes:
                errors.append("GLB contains no meshes.")
            if not gltf.materials:
                errors.append("GLB contains no materials.")

            # Check textures are embedded (each image should have a bufferView)
            missing_buffers = [
                img.name or f"image_{i}"
                for i, img in enumerate(gltf.images)
                if img.bufferView is None and img.uri is None
            ]
            if missing_buffers:
                errors.append(
                    f"GLB has {len(missing_buffers)} texture(s) not embedded: {', '.join(missing_buffers[:3])}"
                )

        except ImportError:
            # pygltflib not installed — skip structural check, rely on file size only
            print("[Korvix3D] pygltflib not available, skipping deep GLB validation.")
        except Exception as e:
            errors.append(f"GLB validation error: {str(e)}")

        return errors

    def execute(self, context):
        if not bridge_manager.is_running:
            self.report({'ERROR'}, "Bridge not running. Please start the bridge first.")
            return {'CANCELLED'}

        selected_objects = [obj for obj in context.selected_objects]
        mesh_objects = [obj for obj in selected_objects if obj.type == 'MESH']

        if not mesh_objects:
            self.report({'ERROR'}, "No mesh objects selected.")
            return {'CANCELLED'}

        if not self.asset_name:
            self.asset_name = mesh_objects[0].name if len(mesh_objects) == 1 else f"selection_{len(mesh_objects)}_objects"

        # --- Pre-export checks ---
        self._set_export_progress(context, status='EXPORTING', progress=0.0)
        preflight_errors = self._preflight_check(context)
        if preflight_errors:
            self._set_export_progress(context, status='ERROR')
            for err in preflight_errors:
                self.report({'ERROR'}, err)
            return {'CANCELLED'}

        try:
            self._set_export_progress(context, progress=10.0)

            # Collect metadata before export (modifies selection, so do it first)
            metadata = FileHandler.get_selected_objects_metadata(selected_objects)
            metadata['source_software'] = 'blender'
            metadata['software_version'] = bpy.app.version_string

            self._set_export_progress(context, progress=20.0)

            # Build asset folder (same structure as .blend export)
            asset_id = str(uuid.uuid4())
            base_export_path = os.path.join(
                bridge_manager.shared_folder,
                "blender",
                bridge_manager.blender_version,
                "exports"
            )
            asset_folder = os.path.abspath(os.path.join(base_export_path, asset_id))
            os.makedirs(asset_folder, exist_ok=True)

            safe_name = "".join(
                c for c in self.asset_name if c.isalnum() or c in (' ', '-', '_')
            ).strip().replace(' ', '_') or "asset"

            self._set_export_progress(context, progress=30.0)

            # --- GLB export ---
            glb_path = self._export_glb(context, selected_objects, asset_folder, safe_name)

            self._set_export_progress(context, progress=70.0)

            # --- Post-export validation ---
            validation_errors = self._validate_glb(glb_path)
            if validation_errors:
                self._set_export_progress(context, status='ERROR')
                for err in validation_errors:
                    self.report({'ERROR'}, err)
                return {'CANCELLED'}

            self._set_export_progress(context, progress=85.0)

            # Attach GLB file info to metadata
            metadata['glb_file_size'] = os.path.getsize(glb_path)
            metadata['has_glb'] = True

            # --- Send message to desktop app ---
            message = {
                "type": "publish_ready",
                "asset_name": self.asset_name,
                "asset_id": asset_id,
                "instance_id": bridge_manager.instance_id,
                "source_software": "blender",
                "software_version": bpy.app.version_string,
                "file_format": ".blend",
                "glb_file_path": glb_path,
                "is_native": True,
                "metadata": metadata,
                "timestamp": time.time(),
            }
            message_file = os.path.join(asset_folder, "message.json")
            bridge_manager._atomic_write_json(message_file, message, indent=2)

            # Notify desktop via messages folder
            msg_name = f"{int(time.time())}_{uuid.uuid4().hex[:8]}.json"
            messages_file = os.path.join(
                bridge_manager.shared_folder,
                "blender",
                bridge_manager.blender_version,
                "messages", "to_software",
                msg_name
            )
            bridge_manager._atomic_write_json(messages_file, message)

            self._set_export_progress(context, status='SUCCESS', progress=100.0)
            self.report({'INFO'}, f"Published '{self.asset_name}' — complete publish form in Korvix3D.")
            return {'FINISHED'}

        except Exception as e:
            self._set_export_progress(context, status='ERROR')
            ErrorHandler().handle_error(f"Publish failed: {str(e)}")
            self.report({'ERROR'}, f"Publish failed: {str(e)}")
            return {'CANCELLED'}

    def invoke(self, context, event):
        selected_objects = [obj for obj in context.selected_objects]
        if not self.asset_name:
            mesh_objects = [obj for obj in selected_objects if obj.type == 'MESH']
            if mesh_objects:
                self.asset_name = mesh_objects[0].name if len(mesh_objects) == 1 else f"selection_{len(mesh_objects)}_objects"
        return context.window_manager.invoke_props_dialog(self, width=500)

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = False

        col = layout.column()
        col.prop(self, "asset_name")
        col.separator()

        # Show pre-flight results
        errors = self._preflight_check(context)
        if errors:
            box = col.box()
            box.alert = True
            box.label(text="Fix these issues before publishing:", icon='ERROR')
            for err in errors[:5]:  # cap at 5 to avoid huge dialogs
                row = box.row()
                row.label(text=f"  • {err[:80]}", icon='DOT')
            if len(errors) > 5:
                box.label(text=f"  ...and {len(errors) - 5} more issue(s).")
        else:
            box = col.box()
            box.label(text="All checks passed. Ready to publish.", icon='CHECKMARK')

        col.separator()
        col.label(text="A GLB will be generated and sent to the Korvix3D desktop app.", icon='INFO')
        col.label(text="Complete the publish form there (title, tags, price, etc.).", icon='BLANK1')

    # Reuse progress helper from KORVIX_OT_export_selected
    _set_export_progress = KORVIX_OT_export_selected._set_export_progress


def register():
    """Register export operators"""
    bpy.utils.register_class(KORVIX_OT_export_selected)
    bpy.utils.register_class(KORVIX_OT_publish_glb)

def unregister():
    """Unregister export operators"""
    try:
        bpy.utils.unregister_class(KORVIX_OT_export_selected)
        bpy.utils.unregister_class(KORVIX_OT_publish_glb)
    except Exception:
        pass

