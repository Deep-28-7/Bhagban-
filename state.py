STATES = {}
LOCKS = {}


def set_state(uid, name, **data):
    STATES[uid] = {"name": name, **data}


def get_state(uid):
    return STATES.get(uid)


def clear(uid):
    STATES.pop(uid, None)


def is_busy(uid):
    return LOCKS.get(uid, False)


def set_busy(uid, value=True):
    LOCKS[uid] = value
