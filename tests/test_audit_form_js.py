"""The audit form in the browser: a website it cannot read must not lock the button."""
import json
import os
import shutil
import subprocess

import pytest

JS = os.path.join(os.path.dirname(__file__), "..", "site", "assets", "js", "main.js")

# Runs the form part of main.js in node with a small stand-in for the page.
RUN = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const norm = src.slice(src.indexOf('  function normaliseSite'), src.indexOf('  /* ----- audit form'));
const part = src.slice(src.indexOf("  var form = document.querySelector('.audit-form[data-endpoint]')"), src.lastIndexOf('})();'));
const web = { value: '', focus() { this.focused = true; } };
const btn = { disabled: false, textContent: 'Get my free audit' };
const status = { className: '', textContent: '', innerHTML: '' };
let submit, sent = [];
const form = {
  querySelector: q => q === '.form-status' ? status : q === '[name="website"]' ? web : btn,
  querySelectorAll: () => [web], getAttribute: () => '/api/audit',
  addEventListener: (n, f) => { submit = f; }
};
const document = { querySelector: () => form };
class FormData { forEach(f) { f(web.value, 'website'); f('a@example.com', 'email'); } }
const SRC_RE = /^x$/, srcTag = '', track = () => {}, showCallStep = () => {};
const fetch = (u, o) => { sent.push(JSON.parse(o.body)); return Promise.resolve({ ok: true, json: () => ({}) }); };
new Function('document', 'FormData', 'SRC_RE', 'srcTag', 'track', 'showCallStep', 'fetch', norm + part)(
  document, FormData, SRC_RE, srcTag, track, showCallStep, fetch);
const go = v => { web.value = v; submit({ preventDefault() {} }); return { disabled: btn.disabled, label: btn.textContent, sent: sent.length, status: status.textContent }; };
const out = { bad: go('name@company.com'), blank: go('my shop'), good: go('company.com') };
out.website = sent[0] && sent[0].website;
setTimeout(() => { out.after = { disabled: btn.disabled, label: btn.textContent, status: status.textContent }; console.log(JSON.stringify(out)); }, 20);
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_unreadable_website_leaves_the_form_ready_for_another_try():
    r = subprocess.run(["node", "-e", RUN, JS], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    for key in ("bad", "blank"):
        assert out[key] == {"disabled": False, "label": "Get my free audit", "sent": 0,
                            "status": "Enter your website like yourcompany.com"}, key
    assert out["good"]["disabled"] and out["good"]["label"] == "Sending\u2026" and out["good"]["sent"] == 1
    assert out["website"] == "https://company.com"
    assert out["after"]["label"] == "Request sent" and out["after"]["status"].startswith("Received.")


def test_button_is_locked_only_after_the_website_check():
    src = open(JS, encoding="utf-8").read()
    form = src[src.index("form.addEventListener('submit'"):]
    assert form.index("Enter your website like yourcompany.com") < form.index("btn.disabled = true")
