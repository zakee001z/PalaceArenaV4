"""Read atlas cells without stray fragments from a neighboring animation frame."""
import pygame
from functools import lru_cache

@lru_cache(maxsize=32)
def read_atlas(path,rows):
    """Extract complete silhouettes, including feet that cross nominal grid lines.

    These illustrated sheets have 48/64 poses, but are not clean tile maps.
    Cutting exact rectangles clips ankles and hands. Assign complete connected
    silhouettes to cells by their centre and retain their full pixel bounds.
    """
    sheet=pygame.image.load(path).convert_alpha();cw=sheet.get_width()/8;ch=sheet.get_height()/rows
    pieces=pygame.mask.from_surface(sheet,80).connected_components(250)
    groups={i:[] for i in range(rows*8)}
    for piece in pieces:
        rect=piece.get_bounding_rects()[0]
        col=min(7,max(0,int(rect.centerx/cw)));row=min(rows-1,max(0,int(rect.centery/ch)))
        groups[row*8+col].append((piece.count(),piece,rect))
    tiles=[]
    for i in range(rows*8):
        if not groups[i]:raise ValueError('Missing complete pose: '+str(path)+' / '+str(i))
        _,piece,rect=max(groups[i],key=lambda item:item[0])
        rect=rect.inflate(6,6).clip(sheet.get_rect())
        local=pygame.mask.Mask(rect.size);local.draw(piece,(-rect.x,-rect.y))
        stencil=local.convolve(pygame.mask.Mask((5,5),fill=True)).to_surface(setcolor=(255,255,255,255),unsetcolor=(0,0,0,0))
        allowed=pygame.Surface(rect.size,pygame.SRCALPHA);allowed.blit(stencil,(-2,-2))
        tile=sheet.subsurface(rect).copy();tile.blit(allowed,(0,0),special_flags=pygame.BLEND_RGBA_MULT)
        # Keep the nominal horizontal cell origin, while allowing extra width.
        canvas=pygame.Surface((round(cw*3),rect.height),pygame.SRCALPHA)
        canvas.blit(tile,(round(cw+rect.left-(i%8)*cw),0));tiles.append(canvas)
    return tiles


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
    sheet=pygame.image.load(path).convert_alpha();cw=sheet.get_width()/8;ch=sheet.get_height()/6
    candidates=[]
    for piece in pygame.mask.from_surface(sheet,80).connected_components(250):
        rect=piece.get_bounding_rects()[0]
        if min(7,int(rect.centerx/cw))==index%8 and min(5,int(rect.centery/ch))==index//8:candidates.append((piece.count(),piece,rect))
    _,piece,rect=max(candidates,key=lambda item:item[0]);rect=rect.inflate(6,6).clip(sheet.get_rect())
    local=pygame.mask.Mask(rect.size);local.draw(piece,(-rect.x,-rect.y))
    allowed=local.convolve(pygame.mask.Mask((5,5),fill=True)).to_surface(setcolor=(255,255,255,255),unsetcolor=(0,0,0,0))
    tile=sheet.subsurface(rect).copy();tile.blit(allowed,(-2,-2),special_flags=pygame.BLEND_RGBA_MULT)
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
