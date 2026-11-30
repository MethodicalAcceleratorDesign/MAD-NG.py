import io
import unittest
from unittest import mock

from pymadng import MAD


class TestJupyterStdoutFallback(unittest.TestCase):
    """Jupyter's ipykernel OutStream (and plain io.StringIO) raise
    io.UnsupportedOperation from fileno() rather than AttributeError, and
    older code only caught the latter, so MAD() would crash immediately
    when used with the default stdout inside such environments.
    """

    def test_stdout_without_fileno_is_forwarded(self):
        fake_stdout = io.StringIO()  # fileno() raises io.UnsupportedOperation
        with MAD(stdout=fake_stdout, redirect_stderr=True) as mad:
            mad.send("io.write('hello from mad-ng\\n')")
            mad.send("py:send(1)")
            self.assertEqual(mad.recv(), 1)

        self.assertIn("hello from mad-ng", fake_stdout.getvalue())

    def test_stderr_without_fileno_is_forwarded(self):
        fake_stdout = io.StringIO()
        fake_stderr = io.StringIO()
        with (
            mock.patch("sys.stderr", fake_stderr),
            MAD(stdout=fake_stdout, redirect_stderr=False) as mad,
        ):
            mad.send("io.stderr:write('oops from mad-ng\\n')")
            mad.send("py:send(1)")
            self.assertEqual(mad.recv(), 1)

        self.assertIn("oops from mad-ng", fake_stderr.getvalue())

    def test_invalid_stdout_still_raises_typeerror(self):
        with self.assertRaises(TypeError):
            MAD(stdout=42)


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
