import ns_pkg.sub.b
from . import sub
from .sub import b as b_alias
from .sub.b import leaf


def use_plain_import():
    return ns_pkg.sub.b.leaf()


def use_from_dot_import():
    return sub.b.leaf()


def use_from_sub_module():
    return b_alias.leaf()


def use_relative_symbol():
    return leaf()
