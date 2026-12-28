
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Panini for Every Language</title>
</head>
<body>

<h1>Panini for Every Language</h1>

<p><strong>Open, tested grammar rules for any language, usable by people and any AI assistant.</strong></p>

<p>AI proposes. Code tests. Speakers decide. Communities own their data.</p>

<blockquote>
<p><strong>Status: early prototype.</strong> It builds and checks word forms. An AI does the translating, and the rules have not yet been shown to improve it.</p>
</blockquote>

<p>Every language gets its own rulebook in a shared format. We borrow Panini's method (short rules, named exceptions, constant testing), not Sanskrit's categories. All 3,983 sutras are included as the <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/method/README.md">shared reference</a>.</p>

<h2>Language registry</h2>

<p>8,623 language entries and 13,773 dialects from Glottolog 5.4, including sign, extinct and constructed languages. Being listed does not mean the grammar can be checked.</p>

<pre><code>langrules find Garhwali
langrules language gbm</code></pre>

<p>Data files, credits and rebuild notes: <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/api/README.md">docs/api</a> and <code>tools/import_registry.py</code>.</p>

<h2>Free data for apps and AI</h2>

<p>Plain JSON files for 8,623 language entries, with grammar data for 124 codes. No key or server is needed. See <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/api/README.md">docs/api</a>, and <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/llms.txt">llms.txt</a> for AI systems. After changing any language data, run:</p>

<pre><code>python tools/build_api.py</code></pre>

<h2>AI-to-AI handoffs</h2>

<p>A small format that keeps the original request, limits, evidence and unknowns intact when work passes between Claude, ChatGPT, DeepSeek or any other AI. See <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/handoff/ai-handoff-v1.txt">the specification</a>.</p>

<pre><code>python handoff/validate_handoff.py handoff/example-request.json
python handoff/compare_handoffs.py before.json after.json</code></pre>

<p>It has not yet been shown to beat a simple checklist. The <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/handoff/testkit/run.md">relay test</a> is ready but has not been run. See also <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/handoff/STANDARDS.md">how it fits with MCP and A2A</a>.</p>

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
<td>Coverage</td>
<td>99 languages now</td>
<td>Demos, plus a Garhwali draft</td>
</tr>
<tr>
<td>Made by</td>
<td>Code, from <a href="https://github.com/unimorph">UniMorph</a> word lists</td>
<td>People, with AI drafts allowed</td>
</tr>
<tr>
<td>Checked by</td>
<td>Scored on hidden dictionary words</td>
<td>Three speakers per rule</td>
</tr>
</tbody>
</table>

<p>The web page also checks doer, object and verb order, using counts from 54 openly licensed Universal Dependencies collections. See <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/SOURCES.md">every source checked</a>.</p>

<p>Learned scores vary widely, from 1% to 100%. Below 70% the checker declines to judge. Rebuild them with <code>python tools/learn_rules.py LISTS docs/data</code> (needs <code>pycountry</code>).</p>

<h2>Publish the web page</h2>

<p>On GitHub, open <strong>Settings &gt; Pages</strong>, choose <strong>Deploy from a branch</strong>, then your main branch and the <code>/docs</code> folder.</p>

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
<tr>
<th>Assistant</th>
<th>How</th>
</tr>
</thead>
<tbody>
<tr>
<td>Claude Code</td>
<td><code>claude mcp add langrules -- langrules serve</code></td>
</tr>
<tr>
<td>Claude or ChatGPT on the web</td>
<td>Host <code>langrules serve --http</code>, then add <code>https://YOUR-HOST/mcp</code> as a custom connector. See <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/HOSTING.md">docs</a></td>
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

<p>You don't need to code. Open an issue and choose <strong>Add a word</strong>, <strong>Suggest a rule</strong> or <strong>Start a language</strong>. See <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a> and <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/GOVERNANCE.md">GOVERNANCE.md</a>.</p>

<h2>How rules are chosen</h2>

<ol>
<li>A rule for a named word beats a general pattern.</li>
<li>A rule can list others it <code>overrides</code>.</li>
<li>If two rules still disagree, the engine reports a conflict and does not guess.</li>
</ol>

<p>A rule becomes <strong>validated</strong> only after three different reviewers approve it. Any rejection marks it <strong>disputed</strong>. Several accepted forms and dialects are supported.</p>

<h2>Current limits</h2>

<ul>
<li>Rules act on dictionary words by changing endings or listing forms. Prefixes, tones, templates and sentence structure are not supported yet.</li>
<li>Checking a form does not show that a translation is accurate or natural.</li>
</ul>

<h2>Related projects</h2>

<p><a href="https://github.com/apertium">Apertium</a>, <a href="https://github.com/giellalt">GiellaLT</a>, <a href="https://github.com/GrammaticalFramework">Grammatical Framework</a> and <a href="https://github.com/unimorph">UniMorph</a> already do important parts of this. Check for existing work in your language first.</p>

<h2>Support PANINI</h2>

<p>PANINI is free and open to everyone. If you find this project useful and would like to support its independent development, you can make a voluntary contribution through UPI.</p>

<p><strong>UPI ID: <code>devansh.negi-2@okhdfcbank</code></strong></p>

<h3>To contribute:</h3>

<ol>
<li>Open any UPI payment app, such as Google Pay, PhonePe, Paytm or BHIM.</li>
<li>Choose <strong>Pay to UPI ID</strong>.</li>
<li>Enter <code>devansh.negi-2@okhdfcbank</code>.</li>
<li>Verify the recipient name displayed by your payment app before paying.</li>
<li>Contribute any amount you wish.</li>
</ol>

<p>Your voluntary contributions help support:</p>

<ul>
<li>Open-source development and maintenance.</li>
<li>Language research and documentation.</li>
<li>Data collection, testing and validation.</li>
<li>Building PANINI as a resource for people, researchers and AI systems worldwide.</li>
</ul>

<p><strong>Every contribution, big or small, makes a difference.</strong></p>

<p>Contributions are entirely optional. PANINI remains free to use, and no feature, data or access is locked behind payment.</p>

<p>Thank you for supporting PANINI and the vision of making language knowledge accessible to everyone.</p>

<h2>Licence</h2>

<p>Code: MIT. Registry: see <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/docs/api/README.md">its credits</a>. Learned rules in <code>docs/data</code> and <code>docs/api/v1/rules</code>: CC BY-SA 3.0 (one language CC BY 4.0, see <code>docs/data/licences.json</code>), derived from UniMorph, largely from Wiktionary; changes: rules and exceptions extracted, some forms omitted. Sutra file: see <a href="https://github.com/devanshnegi/panini-for-every-language/blob/main/method/README.md">its credits</a>. Language data: set by each community in its <code>pack.json</code>.</p>

</body>
</html>
