import json
from pathlib import Path
import shutil
import tempfile
import unittest

import crossforge as c


SAMPLE = '''
function square(x) {
  return x * x;
}
const answer = square(6);
console.log("answer", answer);
console.log("undefined");
if (answer === 36) {
  console.log("matched");
}
let count = 0;
while (count < 2) {
  console.log(count);
  count = count + 1;
}
'''


class CrossforgeTests(unittest.TestCase):
    def test_translate_portable_javascript_and_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'sample.js';source.write_text(SAMPLE,encoding='utf-8')
            output,receipt=c.cross_js_to_rust(root,source,False)
            rust=(output/'src'/'main.rs').read_text(encoding='utf-8')
            self.assertIn('fn f_square',rust);self.assertIn('fn main()',rust)
            self.assertIn('JsValue::String("undefined".to_string())',rust)
            self.assertEqual((output/'source.js').read_text(encoding='utf-8'),SAMPLE)
            self.assertEqual(receipt['crossing'],'javascript-to-rust-001')
            self.assertEqual(receipt['compile'],'not run');self.assertEqual(receipt['behavior'],'not compared')
            side=json.loads(output.with_name(output.name+'.receipt.json').read_text(encoding='utf-8'))
            self.assertEqual(side['source_sha256'],receipt['source_sha256'])
    def test_rejects_unmapped_runtime_and_unsafe_input(self):
        with self.assertRaisesRegex(c.CrossingError,"Unknown name 'fetch'"):
            c.translate('fetch("https://example.test");')
        with self.assertRaisesRegex(c.CrossingError,'console.log'):
            c.translate('console.error("no");')
        with self.assertRaisesRegex(c.CrossingError,'strict equality'):
            c.translate('console.log(1 == "1");')
        with self.assertRaisesRegex(c.CrossingError,'Cannot assign to const'):
            c.translate('const x = 1; x = 2;')
        with self.assertRaisesRegex(c.CrossingError,"Unknown name 'outside'"):
            c.translate('const outside = 2; function nope(x) { return x + outside; }')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'sample.txt';source.write_text('console.log("x");')
            with self.assertRaisesRegex(c.CrossingError,'.js or .mjs'):c.cross_js_to_rust(root,source)
    @unittest.skipUnless(shutil.which('cargo') and shutil.which('node'),'Rust/Cargo and Node are required for native proof')
    def test_native_proof_matches_node(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'sample.js';source.write_text(SAMPLE,encoding='utf-8')
            _,receipt=c.cross_js_to_rust(root,source,True)
            self.assertEqual(receipt['compile'],'passed');self.assertEqual(receipt['behavior'],'matched stdout')


if __name__=='__main__':unittest.main()
