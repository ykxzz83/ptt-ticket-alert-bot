workers = 1

def post_worker_init(worker):
    from app import start_monitor
    start_monitor()
