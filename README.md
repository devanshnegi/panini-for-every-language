
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Panini for Every Language</title>
<style>
  body {
    max-width: 960px;
    margin: 40px auto;
    padding: 0 24px;
    font-family: Arial, Helvetica, sans-serif;
    line-height: 1.7;
    color: #263247;
    background: #ffffff;
  }
  h1, h2, h3 { color: #173b78; line-height: 1.3; }
  h1 { font-size: 2.3rem; }
  h2 { margin-top: 38px; padding-bottom: 8px; border-bottom: 1px solid #e3e8f0; }
  a { color: #2459a6; }
  blockquote {
    border-left: 4px solid #e6a23c;
    padding: 10px 18px;
    margin-left: 0;
    background: #f7f9fc;
  }
  pre {
    background: #f3f5f8;
    padding: 16px;
    border-radius: 8px;
    overflow-x: auto;
  }
  code { font-family: Consolas, monospace; }
  table { width: 100%; border-collapse: collapse; margin: 20px 0; }
  th, td { border: 1px solid #dce3ed; padding: 11px; text-align: left; }
  th { background: #f1f4f9; color: #173b78; }
  .support {
    margin: 45px 0;
    padding: 28px;
    border: 1px solid #dce3ef;
    border-radius: 14px;
    background: #f7f9fc;
  }
  .upi {
    background: white;
    border: 1px solid #dce3ef;
    border-radius: 10px;
    padding: 22px;
    text-align: center;
    margin: 22px 0;
  }
  .upi-id {
    font-size: 22px;
    font-weight: bold;
    color: #173b78;
    overflow-wrap: anywhere;
  }
  button {
    background: #173b78;
    color: white;
    border: none;
    padding: 12px 24px;
    border-radius: 7px;
    cursor: pointer;
    font-size: 15px;
    font-weight: bold;
  }
  button:hover { background: #2459a6; }
  .note { color: #65738a; font-size: 14px; }
</style>
</head>

<body>

<h1>Panini for Every Language</h1>

<p><strong>Open, tested grammar rules for any language, usable by people and any AI assistant.</strong></p>

<p>AI proposes. Code tests. Speakers decide. Communities own their data.</p>

<blockquote>
<strong>Status: early prototype.</strong> It builds and checks word forms.
An AI does the translating, and the rules have not yet been shown to improve it.
</blockquote>

<p>
Every language gets its own rulebook in a shared format. We borrow Panini's
method (short rules, named exceptions, constant testing), not Sanskrit's
categories. All 3,983 sutras are included as the
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/method/README.md">shared reference</a>.
</p>

<h2>Language registry</h2>

<p>
8,623 language entries and 13,773 dialects from Glottolog 5.4, including
sign, extinct and constructed languages. Being listed does not mean the
grammar can be checked.
</p>

<pre><code>langrules find Garhwali
langrules language gbm</code></pre>

<p>
Data files, credits and rebuild notes:
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/api/README.md">docs/api</a>
and <code>tools/import_registry.py</code>.
</p>

<h2>Free data for apps and AI</h2>

<p>
Plain JSON files for 8,623 language entries, with grammar data for 124 codes.
No key or server is needed. See
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/api/README.md">docs/api</a>,
and <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/llms.txt">llms.txt</a>
for AI systems. After changing any language data, run:
</p>

<pre><code>python tools/build_api.py</code></pre>

<h2>AI-to-AI handoffs</h2>

<p>
A small format that keeps the original request, limits, evidence and unknowns
intact when work passes between Claude, ChatGPT, DeepSeek or any other AI.
See <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/handoff/ai-handoff-v1.txt">the specification</a>.
</p>

<pre><code>python handoff/validate_handoff.py handoff/example-request.json
python handoff/compare_handoffs.py before.json after.json</code></pre>

<p>
It has not yet been shown to beat a simple checklist. The
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/handoff/testkit/run.md">relay test</a>
is ready but has not been run. See also
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/handoff/STANDARDS.md">how it fits with MCP and A2A</a>.
</p>

<h2>Two kinds of rules</h2>

<table>
<thead>
<tr>
<th></th>
<th>Learned rules (<code>docs/data</code>)</th>
<th>Speaker rulebooks (<code>languages</code>)</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Coverage</strong></td>
<td>99 languages now</td>
<td>Demos, plus a Garhwali draft</td>
</tr>
<tr>
<td><strong>Made by</strong></td>
<td>Code, from <a href="https://github.com/unimorph">UniMorph</a> word lists</td>
<td>People, with AI drafts allowed</td>
</tr>
<tr>
<td><strong>Checked by</strong></td>
<td>Scored on hidden dictionary words</td>
<td>Three speakers per rule</td>
</tr>
</tbody>
</table>

<p>
The web page also checks doer, object and verb order, using counts from
54 openly licensed Universal Dependencies collections. See
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/SOURCES.md">every source checked</a>.
</p>

<p>
Learned scores vary widely, from 1% to 100%. Below 70% the checker declines
to judge. Rebuild them with
<code>python tools/learn_rules.py LISTS docs/data</code> (needs <code>pycountry</code>).
</p>

<h2>Publish the web page</h2>

<p>
On GitHub, open <strong>Settings &gt; Pages</strong>, choose
<strong>Deploy from a branch</strong>, then your main branch and the
<code>/docs</code> folder.
</p>

<h2>Try it</h2>

<pre><code>pip install -e ".[server]"
langrules make hin करना perfective.m.sg
langrules check tur saat plural saatlar
langrules validate
langrules sutra 1.4.2
langrules new zul "Zulu"     # start any language</code></pre>

<h2>Use it with an AI assistant</h2>

<table>
<thead>
<tr><th>Assistant</th><th>How</th></tr>
</thead>
<tbody>
<tr>
<td>Claude Code</td>
<td><code>claude mcp add langrules -- langrules serve</code></td>
</tr>
<tr>
<td>Claude or ChatGPT on the web</td>
<td>
Host <code>langrules serve --http</code>, then add
<code>https://YOUR-HOST/mcp</code> as a custom connector.
See <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/HOSTING.md">docs</a>.
</td>
</tr>
<tr>
<td>Any other MCP app</td>
<td>Run <code>langrules serve</code></td>
</tr>
<tr>
<td>Any chatbot at all</td>
<td><code>langrules prompt hin "He went home"</code>, then paste the result</td>
</tr>
</tbody>
</table>

<h2>Take part</h2>

<p>
You don't need to code. Open an issue and choose
<strong>Add a word</strong>, <strong>Suggest a rule</strong> or
<strong>Start a language</strong>. See
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>
and
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/GOVERNANCE.md">GOVERNANCE.md</a>.
</p>

<h2>How rules are chosen</h2>

<ol>
<li>A rule for a named word beats a general pattern.</li>
<li>A rule can list others it <code>overrides</code>.</li>
<li>If two rules still disagree, the engine reports a conflict and does not guess.</li>
</ol>

<p>
A rule becomes <strong>validated</strong> only after three different reviewers
approve it. Any rejection marks it <strong>disputed</strong>. Several accepted
forms and dialects are supported.
</p>

<h2>Current limits</h2>

<ul>
<li>Rules act on dictionary words by changing endings or listing forms.
Prefixes, tones, templates and sentence structure are not supported yet.</li>
<li>Checking a form does not show that a translation is accurate or natural.</li>
</ul>

<h2>Related projects</h2>

<p>
<a href="https://github.com/apertium">Apertium</a>,
<a href="https://github.com/giellalt">GiellaLT</a>,
<a href="https://github.com/GrammaticalFramework">Grammatical Framework</a>
and <a href="https://github.com/unimorph">UniMorph</a> already do important
parts of this. Check for existing work in your language first.
</p>

<section class="support" id="support-panini">

<h2>Support PANINI</h2>

<p>
PANINI is free and open to everyone. If you find this project useful and
would like to support its independent development, you can make a voluntary
contribution through UPI.
</p>

<div class="upi">
<p class="note"><strong>SUPPORT OPEN LANGUAGE KNOWLEDGE</strong></p>
<p class="upi-id" id="upi-id">devansh.negi-2@okhdfcbank</p>

<button onclick="copyUPI()" id="copy-button">Copy UPI ID</button>

<p class="note">Use any UPI app to make a voluntary contribution.</p>
</div>

<h3>To contribute</h3>

<ol>
<li>Open any UPI payment app, such as Google Pay, PhonePe, Paytm or BHIM.</li>
<li>Choose <strong>Pay to UPI ID</strong>.</li>
<li>Enter <code>devansh.negi-2@okhdfcbank</code>.</li>
<li>Verify the recipient name displayed by your payment app before paying.</li>
<li>Contribute any amount you wish.</li>
</ol>

<h3>Your voluntary contributions help support</h3>

<ul>
<li>Open-source development and maintenance.</li>
<li>Language research and documentation.</li>
<li>Data collection, testing and validation.</li>
<li>Building PANINI as a resource for people, researchers and AI systems worldwide.</li>
</ul>

<p><strong>Every contribution, big or small, makes a difference.</strong></p>

<p>
Contributions are entirely optional. PANINI remains free to use, and no
feature, data or access is locked behind payment.
</p>

<p>
Thank you for supporting PANINI and the vision of making language knowledge
accessible to everyone.
</p>

</section>

<h2>Licence</h2>

<p>
Code: MIT. Registry: see
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/api/README.md">its credits</a>.
Learned rules in <code>docs/data</code> and <code>docs/api/v1/rules</code>:
CC BY-SA 3.0 (one language CC BY 4.0, see
<code>docs/data/licences.json</code>), derived from UniMorph, largely from
Wiktionary; changes: rules and exceptions extracted, some forms omitted.
Sutra file: see
<a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/method/README.md">its credits</a>.
Language data: set by each community in its <code>pack.json</code>.
</p>

<script>
function copyUPI() {
  const upi = "devansh.negi-2@okhdfcbank";
  const button = document.getElementById("copy-button");

  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(upi).then(() => {
      button.textContent = "UPI ID Copied!";
    }).catch(() => {
      button.textContent = "Copy manually: " + upi;
    });
  } else {
    button.textContent = "Copy manually: " + upi;
  }
}
</script>

</body>
</html>
