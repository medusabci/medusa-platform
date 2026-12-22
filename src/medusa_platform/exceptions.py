"""Expected errors of Platform and its apps: each is an errors.PlatformError,
whose message tells the user what happened and what to do (errors.py)."""

from medusa_platform import errors


class LSLStreamNotFound(errors.PlatformError):

    """Raise to indicate that there is no LSL stream that meet the search
    criteria
    """
    def __init__(self, prop_dict):
        """Class constructor

        Parameters
        ----------
        prop_dict: dict or string
            Dict with the properties that were compared with current LSL
            streams. If string, it is directly assigned to the exception
            message, which avoids problems with pickle to propagate the
            exception across processes using queues.
        """
        # TODO: check strange behaviour when the exception is propagated
        #  trough processes using medusa_interface (mp.queues)
        if isinstance(prop_dict, dict):
            self.prop_dict = prop_dict
            self.prop_list_str = ['%s: %s' % (k, v) for k, v
                                  in self.prop_dict.items()]
            if len(self.prop_list_str) > 0:
                msg = 'No matching LSL streams with %s' % \
                      ', '.join(self.prop_list_str)
            else:
                msg = 'No LSL streams available'
        else:
            msg = prop_dict
        super().__init__(msg)


class UnspecificLSLStreamInfo(errors.PlatformError):

    """Raise to indicate that there is more than one LSL stream that meet the
    search criteria
    """
    def __init__(self, prop_dict):
        """Class constructor

        Parameters
        ----------
        prop_dict: dict or string
            Dict with the properties that were compared with current LSL
            streams. If string, it is directly assigned to the exception
            message, which avoids problems with pickle to propagate the
            exception across processes using queues.
        """
        # TODO: check strange behaviour when the exception is propagated
        #  trough processes using medusa_interface (mp.queues)
        if isinstance(prop_dict, dict):
            prop_list_str = ['%s: %s' % (k, v) for k, v in prop_dict.items()]
            msg = 'The number of streams with %s is greater than 1' %\
                  ', '.join(prop_list_str)
        else:
            msg = prop_dict

        super().__init__(msg)


class NoLSLStreamsAvailable(errors.PlatformError):

    """Raise to indicate that there are no LSL streams available in this moment
    """
    def __init__(self, msg=None):
        """Class constructor

        Parameters
        ----------
        msg: string or None
            Custom message. This parameter avoids problems with pickle to
            propagate the exception across processes using queues.
        """
        # TODO: check strange behaviour when the exception is propagated
        #  trough processes using medusa_interface (mp.queues)

        if msg is None:
            msg = 'No LSL streams available. Configure LSL protocol ' \
                  'before this action.'
        super().__init__(msg)

class LSLStreamTimeout(errors.PlatformError):

    """Raise to indicate that LSL timeout was triggered while receiving data
    """
    def __init__(self, msg=None):
        """Class constructor

        Parameters
        ----------
        msg: string or None
            Custom message. This parameter avoids problems with pickle to
            propagate the exception across processes using queues.
        """
        # TODO: check strange behaviour when the exception is propagated
        #  trough processes using medusa_interface (mp.queues)
        if msg is None:
            msg = 'LSL stream timeout. Check if amplifier is connected.'
        super().__init__(msg)


class IncorrectLSLConfig(errors.PlatformError):

    """Raise to indicate that the current LSL config is invalid for an app or
    process
    """
    def __init__(self, msg=None):
        """Class constructor

        Parameters
        ----------
        msg: string or None
            Custom message. This parameter avoids problems with pickle to
            propagate the exception across processes using queues.
        """
        # TODO: check strange behaviour when the exception is propagated
        #  trough processes using medusa_interface (mp.queues)
        if msg is None:
            msg = 'The LSL configuration is incorrect.'
        super().__init__(msg)


class IncorrectSettingsConfig(errors.PlatformError):

    """Raise to indicate that the current settings config is invalid for an app or
    process
    """
    def __init__(self, msg=None):
        """Class constructor

        Parameters
        ----------
        msg: string or None
            Custom message. This parameter avoids problems with pickle to
            propagate the exception across processes using queues.
        """
        if msg is None:
            msg = 'The settings configuration is incorrect.'
        super().__init__(msg)


class RealTimeComputationOverload(errors.PlatformError):

    """Raise this exception when a program cannot get or process real time data
    with enough speed"""

    def __init__(self, msg=None):
        if msg is None:
            msg = 'This computer cannot process the signals fast enough.'
        super().__init__(msg)


class IncorrectAppVersionTarget(errors.PlatformError):

    """Raise this exception when an app has different target version of the
    current version of the platform"""

    def __init__(self, msg=None):
        if msg is None:
            msg = 'This app has been developed for another version MEDUSA ' \
                  'Platform. Please, install a compatible version'
        super().__init__(msg)
