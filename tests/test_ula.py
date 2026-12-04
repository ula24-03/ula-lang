import unittest
import io
from contextlib import redirect_stdout
from unittest.mock import patch
from src.interpreter import Interpreter, ULAError

class TestULA(unittest.TestCase):

    def run_code(self, source):
        output = io.StringIO()
        with redirect_stdout(output):
            Interpreter().run(source)
        return output.getvalue().strip()

    def test_print(self):
        self.assertEqual(self.run_code('print "ULA"'), "ULA")

    def test_add(self):
        self.assertEqual(self.run_code("print 10 + 20"), "30")

    def test_subtract(self):
        self.assertEqual(self.run_code("print 20 - 5"), "15")

    def test_multiply(self):
        self.assertEqual(self.run_code("print 5 * 5"), "25")

    def test_divide(self):
        self.assertEqual(self.run_code("print 20 / 4"), "5.0")

    def test_modulo(self):
        self.assertEqual(self.run_code("print 10 % 3"), "1")

    def test_variable(self):
        self.assertEqual(self.run_code("let x = 50\nprint x"), "50")

    def test_update(self):
        self.assertEqual(self.run_code("let x = 5\nlet x = x + 2\nprint x"), "7")

    def test_if(self):
        self.assertEqual(self.run_code('if 10 > 5\nprint "OK"\nend'), "OK")

    def test_else(self):
        self.assertEqual(self.run_code('if 1 > 5\nprint "A"\nelse\nprint "B"\nend'), "B")

    def test_repeat(self):
        self.assertEqual(self.run_code("repeat 3\nprint 1\nend"), "1\n1\n1")

    def test_nested(self):
        self.assertEqual(self.run_code("repeat 2\nrepeat 2\nprint 1\nend\nend"), "1\n1\n1\n1")

    def test_negative(self):
        self.assertEqual(self.run_code("print -25"), "-25")

    def test_priority(self):
        self.assertEqual(self.run_code("print 2 + 3 * 4"), "14")

    def test_parentheses(self):
        self.assertEqual(self.run_code("print (2 + 3) * 4"), "20")

    def test_input(self):
        with patch("builtins.input", return_value="ULA"):
            self.assertEqual(self.run_code("input name\nprint name"), "ULA")

    def test_unknown(self):
        with self.assertRaises(ULAError):
            Interpreter().run("unknown")

    def test_missing_end(self):
        with self.assertRaises(ULAError):
            Interpreter().run("repeat 2\nprint 1")

    def test_zero_division(self):
        with self.assertRaises(ULAError):
            Interpreter().run("print 10 / 0")

    def test_undefined(self):
        with self.assertRaises(ULAError):
            Interpreter().run("print unknown")

if __name__ == "__main__":
    unittest.main()
