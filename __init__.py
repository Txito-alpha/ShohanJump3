# -*- coding: utf-8 -*-

def classFactory(iface):
    from .shohan_jump import ShohanJump
    return ShohanJump(iface)
