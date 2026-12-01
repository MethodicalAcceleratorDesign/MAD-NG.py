import io
import unittest
from unittest import mock

from pymadng import MAD


class TestInvalidStdout(unittest.TestCase):
    def test_invalid_stdout_raises_typeerror(self):
        with self.assertRaises(TypeError):
            MAD(stdout=42)

    def test_stdout_without_fileno_raises_typeerror(self):
        with self.assertRaises(TypeError):
            MAD(stdout=io.StringIO())


class TestJupyterCompletion(unittest.TestCase):
    """Tab-completion in a jedi-backed completer can trigger live attribute
    access on MAD-NG references, so pymadng disables jedi in the active
    IPython completer unless explicitly requested. This used to only be
    applied for the terminal IPython shell, never Jupyter notebooks/lab
    (ZMQInteractiveShell), which expose the same Completer interface.
    """

    class _FakeCompleter:
        use_jedi = True

    class _FakeZMQInteractiveShell:
        def __init__(self):
            self.Completer = TestJupyterCompletion._FakeCompleter()

    def test_jedi_disabled_for_jupyter_shell(self):
        fake_shell = self._FakeZMQInteractiveShell()
        with mock.patch("builtins.get_ipython", lambda: fake_shell, create=True), MAD():
            pass
        self.assertFalse(fake_shell.Completer.use_jedi)

    def test_jedi_left_alone_when_requested(self):
        fake_shell = self._FakeZMQInteractiveShell()
        with (
            mock.patch("builtins.get_ipython", lambda: fake_shell, create=True),
            MAD(ipython_use_jedi=True),
        ):
            pass
        self.assertTrue(fake_shell.Completer.use_jedi)


if __name__ == "__main__":
    unittest.main()
