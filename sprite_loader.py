"""Read atlas cells without stray fragments from a neighboring animation frame."""
import pygame


def isolate_fighter(tile):
    """Keep the connected fighter silhouette and its two-pixel soft edge.

    Some source poses extend across a cell boundary, leaving a detached hand or
    foot in the following cell. The PNG remains unchanged; this corrects how the
    game reads physical fighter frames. Energy-effect frames are exempt below.
    """
    pieces = pygame.mask.from_surface(tile, threshold=80).connected_components()
    if not pieces:
        return tile.copy()
    body = max(pieces, key=lambda piece: piece.count())
    # Convolution expands the body by two pixels to preserve antialiased edges.
    expanded = body.convolve(pygame.mask.Mask((5, 5), fill=True))
    stencil = expanded.to_surface(setcolor=(255, 255, 255, 255),
                                  unsetcolor=(0, 0, 0, 0))
    allowed = pygame.Surface(tile.get_size(), pygame.SRCALPHA)
    allowed.blit(stencil, (-2, -2))
    result = tile.copy()
    result.blit(allowed, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return result


def load_fighter_cells(path):
    atlas = pygame.image.load(path).convert_alpha()
    return [_read_cell(atlas, index) for index in range(48)]


def load_fighter_portrait(path,index=32):
    """Selection portraits do not require preparing every animation frame."""
    atlas = pygame.image.load(path).convert_alpha()
    tile = _read_cell(atlas, index)
    return tile.subsurface(tile.get_bounding_rect(min_alpha=50)).copy()


def _read_cell(atlas, index):
    width, height = atlas.get_width() // 8, atlas.get_height() // 6
    padding = 32
    row, column = divmod(index, 8)
    tile = pygame.Surface((width + padding * 2, height), pygame.SRCALPHA)
    if index in (36, 37):
        tile.blit(atlas, (padding, 0), (column * width, row * height, width, height))
        return tile
    tile.blit(atlas, (padding - column * width, -row * height))
    return isolate_fighter(tile)
