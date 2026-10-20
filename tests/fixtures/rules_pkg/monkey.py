from . import target


def patch():
    target.leaf = lambda: None


def use_patched():
    return target.leaf()
