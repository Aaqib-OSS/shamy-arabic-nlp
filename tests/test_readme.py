"""The examples in README.md are run as doctests, so a copy-paste cannot drift.

pytest cannot read a fenced markdown block on its own: the closing ``` ends up in the
expected output and every example "fails". The blocks are pulled out here instead.
"""

import doctest
import pathlib
import re

README = pathlib.Path(__file__).resolve().parent.parent / "README.md"
BLOCK = re.compile(r"^```python\n(.*?)^```", re.DOTALL | re.MULTILINE)


def test_readme_examples():
    text = README.read_text(encoding="utf-8")
    blocks = [match.group(1) for match in BLOCK.finditer(text)]
    assert blocks, "no ```python blocks found in README.md"

    globs = {}
    runner = doctest.DocTestRunner(optionflags=doctest.ELLIPSIS)
    for number, block in enumerate(blocks, start=1):
        test = doctest.DocTestParser().get_doctest(
            block, dict(globs), f"README.md block {number}", str(README), 0
        )
        runner.run(test)
        globs.update(test.globs)

    assert runner.tries > 0, "no >>> examples found in README.md"
    assert runner.failures == 0
