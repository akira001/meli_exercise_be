
def update_or_create(session, model, defaults=None, **kwargs):
    instance = session.query(model).filter_by(**kwargs).first()
    if instance:
        for key, value in (defaults or {}).items():
            setattr(instance, key, value)
    else:
        params = {**kwargs, **(defaults or {})}
        instance = model(**params)
        session.add(instance)
    session.commit()
    return instance

def get_or_create(session, model, defaults=None, **kwargs):
    instance = session.query(model).filter_by(**kwargs).first()
    if instance:
        return instance, False
    else:
        params = {**kwargs, **(defaults or {})}
        instance = model(**params)
        session.add(instance)
        session.commit()
        return instance, True
