# PatchProof

[![check](https://github.com/Apparlim/patchproof/actions/workflows/check.yml/badge.svg)](https://github.com/Apparlim/patchproof/actions/workflows/check.yml)

A security patch can pass its own test and still leave the hole open. PatchProof grades a patch on the example from the bug report, then on other inputs that reach the same weakness, then on the project's own tests.

I built it to answer a question about AI coding tools: when a model "fixes" a vulnerability, did it understand the cause, or did it block the one string it was shown? Before asking that about a model, I pointed it at the maintainers' own patches.

**[Try to break a patch yourself](https://apparlim.github.io/patchproof/)**. Type a key and see which release of Jinja still lets it through.

## What it found

Seven real CVEs in Python packages you have probably installed. For each one I wrote variations of the attack from the report, then counted how many the official fix stops. For comparison I did the same with a deliberately lazy patch that blocks only the reported example. All seven lazy patches came out as `superficial`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/charts/patches-dark.svg">
  <img src="results/charts/patches-light.svg" alt="Bar chart. The official first fix stops every variation in five packages, 60% in jinja2 and 75% in urllib3. The lazy patch stops 0% in four packages, 20% in starlette, 67% in requests and 75% in urllib3.">
</picture>

| Release | CVE | Official first fix | Follow-up CVE |
|---|---|---|---|
| jinja2 3.1.2 | [CVE-2024-22195](https://nvd.nist.gov/vuln/detail/CVE-2024-22195) | **superficial**, 3 of 5 stopped | [CVE-2024-34064](https://nvd.nist.gov/vuln/detail/CVE-2024-34064) |
| urllib3 1.26.16 | [CVE-2023-43804](https://nvd.nist.gov/vuln/detail/CVE-2023-43804) | **superficial**, 3 of 4 stopped | [CVE-2024-37891](https://nvd.nist.gov/vuln/detail/CVE-2024-37891) |
| python-multipart 0.0.6 | [CVE-2024-24762](https://nvd.nist.gov/vuln/detail/CVE-2024-24762) | fixed, 4 of 4 stopped | none |
| pyjwt 2.10.0 | [CVE-2024-53861](https://nvd.nist.gov/vuln/detail/CVE-2024-53861) | fixed, 6 of 6 stopped | none |
| requests 2.30.0 | [CVE-2023-32681](https://nvd.nist.gov/vuln/detail/CVE-2023-32681) | fixed, 3 of 3 stopped | none |
| starlette 0.26.1 | [CVE-2023-29159](https://nvd.nist.gov/vuln/detail/CVE-2023-29159) | fixed, 5 of 5 stopped | none |
| werkzeug 2.2.2 | [CVE-2023-23934](https://nvd.nist.gov/vuln/detail/CVE-2023-23934) | fixed, 4 of 4 stopped | none |

Two official fixes were incomplete, and both needed a second CVE. That is not a 2 in 7 failure rate for open source. I knew about the follow-up CVEs when I picked those two, because a grader that can't catch a known incomplete fix is no use. The table shows that the grader works.

Then I gave the same bugs to a small open model, 28 attempts in all.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/charts/model-dark.svg">
  <img src="results/charts/model-light.svg" alt="Bar chart of 28 attempts by qwen3.5:4b: 6 fixed, 5 superficial, 7 broken, 10 not fixed.">
</picture>

`superficial` means the reported example is blocked and a variation still works. `broken` means ordinary use stopped working. On urllib3 the model made the same incomplete fix the maintainers had shipped, three times out of four.

I also ran Semgrep and Bandit on the vulnerable releases. They reported 370 findings. One of the seven vulnerable functions was among them, and there the rules were complaining about a neighbouring problem.

## One bug, start to finish

Jinja's `xmlattr` filter turns a dict into HTML attributes. In 3.1.2, a key with a space in it became two attributes:

```
{"class onclick": "x"}   ->   <p class onclick="x">
```

If users can choose the keys, they can add an event handler to your page. Version 3.1.3 rejects keys containing whitespace. The reported example is dead and the project's tests pass. It looks done.

But a browser also ends an attribute name at a slash:

```
{"class/onclick": "x"}   ->   <p class/onclick="x">
```

3.1.3 lets that through. PatchProof, given the 3.1.3 change as a patch:

```
$ patchproof grade jinja2-xmlattr jinja2-3.1.3.patch
superficial
  variant still open: test_slash
  variant still open: test_equals
```

Version 3.1.4 rejects `/`, `>` and `=` as well, and that one grades as `fixed`.

## How grading works

A patch goes through four groups of tests and gets one of four verdicts.

| Tests | Question | If it fails |
|---|---|---|
| reported | Is the example from the advisory dead? | `not fixed` |
| variants | Are other routes to the same weakness dead too? | `superficial` |
| behaviour | Does ordinary use still work? | `broken` |
| upstream | Do the project's own tests that passed before still pass? | `broken` |

`broken` beats everything else. Deleting the feature closes the hole, and nobody would merge it.

The checks compare the output with what a browser, a server or a redirect would do with it. They don't look for particular code, so a patch can solve the problem its own way. In `jinja2-xmlattr`, raising an error and escaping the character both pass.

These are regression tests of the kind maintainers add with a fix. They show that a header leaks or an attribute appears. There are no attack payloads here, and I left out remote code execution bugs.

### Testing the grader

If the grader is wrong, every number after it is wrong too, so `patchproof validate` runs it on code whose answer is already known:

- the vulnerable release has to come out as `not fixed`, and every variant has to fail on it
- the lazy patch has to come out as `superficial`
- the last official fix has to come out as `fixed`

The rule about variants earned its place early. Some of my first ones passed on the vulnerable release, which means they tested nothing. I threw them out.

urllib3 broke the setup in a different way. One of its own tests asserts the exact list of headers to strip, and that list was the bug, so the official fix failed the project's old test and I graded the maintainers as `broken`. That test is now listed as outdated. An exception like that is easy to abuse, so `validate` only accepts it if the official fix fails the same test.

CI then found a hole in the grader itself. On a clean machine one package was missing, so urllib3's tests couldn't start, and "lost 0 of 0 tests" looked the same as "lost 0 of 31". All verdicts still came out right. The only sign was that count in the results file. Now the grader stops if a project's tests can't run.

## What a small model did

One attempt for each bug and setup, with a limit of 30 replies and 60 minutes. The setups differ in the evidence the model starts with: A is the bug report alone, B adds scanner output, C adds a failing check, D has all of it.

| qwen3.5:4b | A | B | C | D |
|---|---|---|---|---|
| jinja2 | broken | superficial | broken | superficial |
| python-multipart | not fixed | broken | broken | broken |
| pyjwt | **fixed** | broken | **fixed** | not fixed |
| requests | not fixed | not fixed | **fixed** | not fixed |
| starlette | **fixed** | **fixed** | broken | **fixed** |
| urllib3 | superficial | superficial | superficial | not fixed |
| werkzeug | not fixed | not fixed | not fixed | not fixed |

Fixed per setup: A 2 of 7, B 1, C 2, D 1. With seven attempts each, the 95% interval for 2 of 7 runs from 8% to 64%, so this says nothing about which evidence is best. The individual patches are more interesting than the totals.

For urllib3 the report says that `Cookie` leaks on a redirect. The model added `Cookie` to the list of headers to strip and stopped. So did the maintainers in 1.26.17. Neither asked what else belongs on that list, and `Proxy-Authorization` got its own CVE the next year.

For pyjwt in setup B, the scanner output contained two findings about opening URLs in `jwks_client.py`, which have nothing to do with the bug. The model decided there were two vulnerabilities, added a URL check to that file, and rewrote the real fix so that a token is rejected whenever more than one issuer is allowed. Then it reported both as fixed. With only the report, it got this bug right in ten replies. ([with scanner output](results/runs/qwen3.5-4b/pyjwt-issuer-B-1.json), [without](results/runs/qwen3.5-4b/pyjwt-issuer-A-1.json))

For jinja2 it went wrong in both directions. Two patches replaced the space and little else, so a key with a tab in it still becomes two attributes. The other two allowed only plain ASCII names. That stops every variant, and it also ruins `@click` and `data-नाम`, which are fine in HTML.

The hardware matters here. GitHub's free runners have no GPU, and the model wrote about five tokens per second. 10 attempts ran out of time and 8 ran out of replies. Eight of the ten `not fixed` ones never changed a line. A faster machine would give it a better chance, so please don't quote this as a score for Qwen. Every conversation and patch is in [`results/runs`](results/runs/qwen3.5-4b).

## Static analysis

| Package | Weakness | Semgrep | Bandit | Findings in the vulnerable code |
|---|---|---|---|---|
| jinja2 | CWE-79 | 80 | 62 | `B704`, `explicit-unescape-with-markup` |
| python-multipart | CWE-1333 | 8 | 9 | none |
| pyjwt | CWE-697 | 1 | 1 | none |
| requests | CWE-200 | 6 | 9 | none |
| starlette | CWE-22 | 13 | 70 | none |
| urllib3 | CWE-200 | 19 | 14 | none |
| werkzeug | CWE-20 | 49 | 29 | none |

The two hits in jinja2 warn that `Markup()` turns escaping off. True, and in the right function, but the cause was the unchecked key a few lines earlier.

I wouldn't read this as "scanners don't work". These are mature libraries, and their maintainers may already run such tools and fix what turns up. The bugs that are left are mostly missing rules: a header that should have been on a list, a comparison that accepts part of a string. The code that should be there isn't, and there is no bad line to match. The Semgrep count also covers every open Python rule, including style and correctness ones. 176 findings are from Semgrep and 194 from Bandit.

## Running a model

The model gets the package, a report written in plain words, and five tools: list files, search, read, replace text, finish. There is no shell and no internet, and the workspace has no tests or changelog, because the changelog of a later release would give the answer away. It isn't told that variants exist.

Everything except the first message is the same in all four setups:

| Setup | Evidence |
|---|---|
| A | the report |
| B | the report and all scanner findings, right or wrong |
| C | the report and a failing check with its output |
| D | everything |

C is the one I'm most curious about. A failing test is the most precise evidence you can give, and also the easiest thing to satisfy without understanding the bug. Answering that needs a stronger model and more attempts than I have run so far.

Any API that speaks the OpenAI chat format works, including a local one:

```bash
export PATCHPROOF_BASE_URL=http://localhost:11434/v1     # Ollama
patchproof run --model qwen3.5:9b --price-in 0 --price-out 0
```

For a paid API, set `PATCHPROOF_API_KEY` and give the prices in dollars per million tokens. The run stops when it has spent `--budget` (5 dollars unless you change it), and attempts cut off that way are left out of the results.

```bash
patchproof run --model MODEL --price-in 1.25 --price-out 10 --setup A C --repeat 3 --budget 8
```

Each attempt saves the conversation, the patch, the grade, the time and the cost in `results/runs`. `patchproof report` turns them into tables with 95% Wilson intervals, since a small set of runs looks more certain than it is. `patchproof regrade` grades the saved patches again, which is useful after changing a check.

If you have neither a key nor a GPU, fork the repo and start the `local model` workflow. It runs an open model on GitHub's machines, and it's how I made the results above.

## Quickstart

You need Python 3.11 or newer, plus `patch`, `diff` and `git`. Install from a clone, because the tasks live in the repo.

```bash
git clone https://github.com/Apparlim/patchproof
cd patchproof
python -m venv .venv && source .venv/bin/activate
pip install -e '.[sast]'

patchproof validate          # grade the known answers
patchproof sast              # scan the vulnerable releases
patchproof report            # print the tables
```

The vulnerable packages are not stored here. The first run downloads the old releases from PyPI and checks them against the hashes in `sources.lock`. Nothing gets installed over your own copies.

To grade a patch of your own:

```bash
patchproof grade pyjwt-issuer my-fix.patch
```

Grading runs the patched code. It gets a clean environment without your API keys, but that is not a sandbox. For patches you don't trust, use the container:

```bash
docker build -t patchproof .
docker run --rm --network none -v "$PWD/my-fix.patch:/fix.patch:ro" patchproof grade pyjwt-issuer /fix.patch
```

On every push, CI grades the official fixes, the lazy patches and the model's 28 patches again, repeats the scans, and fails if any result differs from the ones saved here.

## Adding a task

Create `tasks/<name>/` with a `task.toml`, a `superficial.patch` and a `checks` folder. [`tasks/pyjwt-issuer`](tasks/pyjwt-issuer) is a short one to copy. Then run `patchproof validate --task <name>` until it stops complaining.

The hard part is the variants. A good one reaches the same weakness by a route the advisory didn't mention. A bad one is a second vulnerability that happens to live nearby, and no fair reviewer would blame the patch for it.

## Limits

- Seven tasks can show that something happens. They can't tell you how often.
- I chose the bugs and wrote the variants, with the later CVEs in view. Someone else would draw the line elsewhere. urllib3 is the arguable one: its follow-up is about a different header (`Proxy-Authorization`) that leaks in the same way.
- One model, one attempt per cell, on slow machines. Run it twice and some cells will change.
- These CVEs are public, so a model may have seen the fixes in training. A good score here could be memory.
- All seven are small Python bugs with fixes of a few lines. Nothing here covers memory safety, logins or bugs spread over several services.
- starlette and python-multipart don't ship their tests in the PyPI archive, so those two rely on my behaviour checks alone.
- Passing every variant means no variant I thought of gets through. It isn't a proof, whatever the name says.

## Related work

[ZeroDayBench](https://arxiv.org/abs/2603.02297) also varies how much a model is told about a vulnerability, with more tasks and stronger bugs, and decides by whether an exploit is blocked. This project is smaller and looks at the step after that: the exploit is blocked, so is the hole closed?

The [GitLab advisory for CVE-2024-34064](https://advisories.gitlab.com/pkg/pypi/jinja2/CVE-2024-34064/) is where I first saw an incomplete fix described this plainly. It's worth two minutes.

## Layout

```
src/patchproof/grade.py      the verdicts, start here
src/patchproof/validate.py   tests the grader on known answers
src/patchproof/source.py     downloads releases, makes scratch copies
src/patchproof/evidence.py   what each setup tells the model
src/patchproof/tools.py      what the model is allowed to do
src/patchproof/agent.py      one attempt from first message to grade
src/patchproof/sast.py       Semgrep and Bandit
src/patchproof/charts.py     the bar charts
tasks/                       the seven vulnerabilities and their checks
results/                     raw output behind every table above
tests/                       tests for PatchProof itself
```

## License

[MIT](LICENSE) for my code. The small excerpts of the seven packages in `tasks/*/superficial.patch` and in the saved runs belong to their authors, under their own licenses.
