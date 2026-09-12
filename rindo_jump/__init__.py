# -*- coding: utf-8 -*-
def classFactory(iface):
    from .rindo_jump import RindoJump
    return RindoJump(iface)
