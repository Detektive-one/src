#!/usr/bin/env python3
"""
tiled_to_aether.py – quick demo that loads a TMX file *without* touching the
Aether code base yet.  It merely verifies that pytmx can read the file and
prints some basic information (size, layers, objects, etc.) and then renders
the map in a **fixed‑size** window with automatic scaling.
"""

# ──────────────────────────────────────────────────────────────────────────────
# Imports
# ─────────────────────────────────────────────────────────────────────────────
import os
import sys

try:
    import pytmx
except ImportError:
    print("pytmx is not installed.  Install it with:\n    pip install pytmx")
    sys.exit(1)

# Try to import pygame – if it’s missing we’ll skip the rendering part.
try:
    import pygame
    _HAS_PYGAME = True
except ImportError:  # pragma: no cover – unit tests never hit the rendering branch
    _HAS_PYGAME = False

# ──────────────────────────────────────────────────────────────────────────────
# Constants – choose your desired window size
# ─────────────────────────────────────────────────────────────────────────────
DISPLAY_W, DISPLAY_H = 1024, 768      # you can change this to 800x600, 1280x720, etc.

# ──────────────────────────────────────────────────────────────────────────────
# Helper: pretty‑print the map header
# ─────────────────────────────────────────────────────────────────────────────
def print_header(tmx: pytmx.TiledMap):
    """Print a human‑readable summary of the map header."""
    print("\n=== TMX MAP HEADER ===")
    map_name = tmx.properties.get("name", "(none)")
    print(f"  Name          : {map_name}")
    print(f"  Width (tiles) : {tmx.width}   Height (tiles) : {tmx.height}")
    print(f"  Tile size     : {tmx.tilewidth}x{tmx.tileheight} px")
    print(f"  Orientation   : {tmx.orientation}")
    print(f"  Render order  : {tmx.renderorder}")
    bg = getattr(tmx, "backgroundcolor", None) or "(none)"
    print(f"  Background    : {bg}")
    tile_count = len(tmx.tilesets) * tmx.width * tmx.height
    print(f"  Tile count    : {tile_count}")
    print("======================\n")

# ──────────────────────────────────────────────────────────────────────────────
# Helper: iterate over all tile layers and count non‑empty tiles
# ─────────────────────────────────────────────────────────────────────────────
def analyse_layers(tmx: pytmx.TiledMap):
    print("=== TILE LAYERS ===")
    for layer in tmx.visible_layers:
        if isinstance(layer, pytmx.TiledTileLayer):
            tiles_in_layer = 0
            for tile in layer:
                gid = tile.gid if hasattr(tile, "gid") else tile[2]
                if gid != 0:
                    tiles_in_layer += 1
            print(f"  Layer '{layer.name}' ({layer.width}x{layer.height}) -> "
                  f"{tiles_in_layer} non‑empty tiles")
    print("===================\n")

# ──────────────────────────────────────────────────────────────────────────────
# Helper: list all object groups and their entities
# ─────────────────────────────────────────────────────────────────────────────
def analyse_objects(tmx: pytmx.TiledMap):
    print("=== OBJECT GROUPS ===")
    for group in tmx.visible_layers:
        if isinstance(group, pytmx.TiledObjectGroup):
            print(f"  Group '{group.name}' contains {len(group)} objects")
            for obj in group:
                print(f"    • {obj.name or 'unnamed'} ({obj.type or 'type‑less'}) at "
                      f"({obj.x:.0f}, {obj.y:.0f}) size ({obj.width}x{obj.height})")
    print("===================\n")

# ──────────────────────────────────────────────────────────────────────────────
# Rendering helper – draws a *pytmx* map that has been loaded with pygame
# (i.e. via pytmx.load_pygame).  The function runs a minimal event loop.
# ─────────────────────────────────────────────────────────────────────────────
def render_map(tmx: pytmx.TiledMap, tmx_path, fps: int = 60):
    """Open a pygame window and paint the visible tile layers."""
    if not _HAS_PYGAME:  # pragma: no cover
        return

    # Initialise pygame once
    pygame.init()
    screen = pygame.display.set_mode((DISPLAY_W, DISPLAY_H))
    pygame.display.set_caption(f"TMX Demo – {tmx_path}")

    # ------------------------------------------------------------------------
    # Build a full‑size surface containing the whole map (no camera scrolling
    # yet).  This is inexpensive because the map is only 2720x384 px.
    # ------------------------------------------------------------------------
    map_pixel_w = tmx.width * tmx.tilewidth
    map_pixel_h = tmx.height * tmx.tileheight
    map_surface = pygame.Surface((map_pixel_w, map_pixel_h))
    map_surface.fill((0, 0, 0))

    for layer in tmx.visible_layers:
        if isinstance(layer, pytmx.TiledTileLayer):
            for x, y, gid in layer:
                if gid:
                    tile_img = tmx.get_tile_image_by_gid(gid)
                    if tile_img:
                        # Tiles are placed in Tiled’s coordinate system (top‑left origin).
                        map_surface.blit(tile_img, (x * tmx.tilewidth, y * tmx.tileheight))

    # ------------------------------------------------------------------------
    # Scale the map to fit the preset display size.  We use the *minimum*
    # scale factor so that the map fits entirely inside the window and keep
    # the aspect ratio.
    # ------------------------------------------------------------------------
    scale_x = DISPLAY_W / map_pixel_w
    scale_y = DISPLAY_H / map_pixel_h
    scale = min(scale_x, scale_y)

    scaled_w = int(map_pixel_w * scale)
    scaled_h = int(map_pixel_h * scale)
    scaled_map = pygame.transform.smoothscale(map_surface, (scaled_w, scaled_h))

    # ------------------------------------------------------------------------
    # Camera: start at the bottom‑left corner of the map.  Tiled’s origin is
    # top‑left, so we flip the y‑position when blitting.  The map will be
    # anchored to the bottom‑left of the screen.
    # ------------------------------------------------------------------------
    offset_x = 0  # can be changed for panning
    offset_y = DISPLAY_H - scaled_h  # bottom‑left alignment

    clock = pygame.time.Clock()
    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False

        # Clear screen
        screen.fill((0, 0, 0))

        # Blit the scaled map onto the screen at the calculated offset
        screen.blit(scaled_map, (offset_x, offset_y))

        pygame.display.flip()
        clock.tick(fps)

    pygame.quit()

# ──────────────────────────────────────────────────────────────────────────────
# Main driver
# ─────────────────────────────────────────────────────────────────────────────
def main():
    tmx_path = os.path.join(os.path.dirname(__file__), "level25.tmx")

    if not os.path.exists(tmx_path):
        print(f"ERROR: {tmx_path} does not exist.  Check your working directory.")
        sys.exit(1)

    print(f"Loading TMX file: {tmx_path}\n")

    # Load the map *with* pygame support if the library is present.
    if _HAS_PYGAME:
        pygame.init()
        # Dummy window – size is irrelevant, only the existence matters.
        pygame.display.set_mode((1, 1))

    if _HAS_PYGAME:
        # `load_pygame` loads the tileset images as pygame surfaces.
        tmx = pytmx.load_pygame(tmx_path)
    else:
        tmx = pytmx.TiledMap(tmx_path)

    # Basic sanity check – make sure we got a map
    print_header(tmx)
    analyse_layers(tmx)
    analyse_objects(tmx)

    print("✅ TMX file loaded successfully – no exceptions thrown!\n")

    # Optional rendering
    if _HAS_PYGAME:
        print("pygame detected – launching a rendering window…")
        render_map(tmx, tmx_path)
    else:  # pragma: no cover – tests never hit this branch
        print("pygame not found – rendering skipped.  Install it with:\n"
              "    pip install pygame\n"
              "or run the script again once pygame is available.")

if __name__ == "__main__":
    main()