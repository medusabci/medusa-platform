"""Run by test_logs.py in a process of its own, standing in for Platform's
main process: setting up the log changes the whole process (handlers,
exception hooks), which must not leak into the other tests.

It logs from the main process, from a thread that fails and from a child
process, as an app's process does.
"""
import logging
import multiprocessing
import threading
from queue import Empty

from medusa_platform import errors, logs


def fail_in_thread():
    raise RuntimeError('uncaught in a thread')


def child(queue):
    logs.configure_child(queue)
    logger = logging.getLogger('test.child')
    logger.info('from the child process')
    try:
        1 / 0
    except ZeroDivisionError:
        logger.exception('failed in the child process')


def write_child_records(queue, wait):
    """What MedusaInterfaceListener does in Platform."""
    try:
        while True:
            message = queue.get(timeout=wait)
            assert message['info_type'] == logs.INFO_LOG_RECORD
            logs.handle_child_record(message['info'])
    except Empty:
        pass


if __name__ == '__main__':
    logs.configure()
    errors.catch_uncaught()
    logging.getLogger('test.main').info('from the main process')
    logs.get_logger('test.main').warning('shown in the log panel',
                                         show=True)

    thread = threading.Thread(target=fail_in_thread, name='worker')
    thread.start()
    thread.join()

    queue = multiprocessing.Queue()
    process = multiprocessing.Process(target=child, args=(queue,),
                                      name='AppProcess')
    process.start()
    while process.is_alive():
        write_child_records(queue, wait=0.1)
    process.join()
    write_child_records(queue, wait=1)
