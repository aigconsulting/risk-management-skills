def score(probability, impact, probability_scale, impact_scale):
    """Ordinal product only; no threshold or implicit rating."""
    for scale in (probability_scale, impact_scale):
        if not isinstance(scale, (list, tuple)) or not scale or any(type(x) is not int or x <= 0 for x in scale) or len(set(scale)) != len(scale):
            raise ValueError('explicit positive integer scale required')
    for value, scale in ((probability, probability_scale), (impact, impact_scale)):
        if value is not None and (type(value) is not int or value not in scale):
            raise ValueError('value outside explicit scale')
    if probability is None or impact is None:
        return None
    return probability * impact
