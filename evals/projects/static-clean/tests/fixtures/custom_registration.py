from .plugins import register


class Prepared:
    pass


@register
def _prepared():
    return Prepared()
