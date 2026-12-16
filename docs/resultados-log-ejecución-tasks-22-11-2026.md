  ~/IdeaProjects/TFG-IntelliJ/harnesslab ❯ python -m pytest -q                                                                                took  5s  harnesslab
........................                                                                                                                                        [100%]
24 passed in 0.54s

  ~/IdeaProjects/TFG-IntelliJ/harnesslab ❯ harnesslab candidates                                                                                         harnesslab

p1 f1e511a21  2026-09-01  [pre-commit.ci] pre-commit autoupdate (#11373)                          commit automático
p1 b99a594da  2026-09-03  Fix pyreverse crash for uninferable named classes (#11184)              no cierra ninguna issue
p1 dc94b82e2  2026-09-06  Implement chained comparison improvements and related checks (#7611)    no cierra ninguna issue
p1 a2e70a2a2  2026-09-06  Document how to run the pre-commit hook only on pre-push (#11385)       no cambia código de pylint/
p1 eb8442275  2026-09-06  Fix the ruff failure that keeps pre-commit.ci red on main (#11389)      no cambia tests/
p1 92b631fac  2026-09-06  Ignore collections.abc.Callable and Buffer in too-many-ancestors (#113  no cierra ninguna issue
OK 5e00da601  2026-09-06  Fix a crash in unnecessary-default-type-args for an empty tuple subscr  
p1 4f303f68e  2026-09-06  Fix unnecessary-direct-lambda-call when the lambda supplies a class-bo  no cierra ninguna issue
OK 5f86c2dd7  2026-09-06  Clarify the target of no-else elif suggestions (#11362)                 
p1 9d0dd1d9d  2026-09-06  Improve py-version guidance for multi-version projects (#11366)         no cambia código de pylint/
p1 af3930e13  2026-09-06  Bump the github-actions group across 1 directory with 3 updates (#1138  commit automático
p1 68f02810f  2026-09-08  [pre-commit.ci] pre-commit autoupdate (#11397)                          commit automático
p1 fd4d32fe8  2026-09-12  tests: skip the symlink functional test on Windows (#11360)             no cambia código de pylint/
p1 163b29062  2026-09-12  Fix declare-non-slot false positives for ClassVar annotations (#11394)  no cierra ninguna issue
p1 0647f57b1  2026-09-12  Add Pyreverse primer (#10974)                                           no cierra ninguna issue
p1 d03727c85  2026-09-12  Upgrade astroid to 4.3.1 (#11234)                                       no cambia código de pylint/
p1 9d789cf61  2026-09-13  Use a parameter's default as the mode of an ``open`` call (#11415)      no cierra ninguna issue
p1 7845f22c1  2026-09-13  Add regression tests for previously fixed open issues (#11043)          no cambia código de pylint/
p1 3cc06885f  2026-09-13  Update towncrier requirement from <26,>=24.8 to >=24.8,<27 in the pip   commit automático
p1 a443dd3d8  2026-09-13  Fix bad-exception-cause false positive when the cause's bases are unkn  no cierra ninguna issue
OK 92bb20df6  2026-09-13  Fix not-callable false positive for types.FunctionType (#11383)         
p1 ba5c0c79b  2026-09-15  [pre-commit.ci] pre-commit autoupdate (#11426)                          commit automático
p1 5bfab1e72  2026-09-20  Bump the github-actions group with 3 updates (#11433)                   commit automático
OK 1ba410371  2026-09-21  Fix false positive unnecessary-negation on dict view comparisons (#114  
p1 387e4852c  2026-09-22  [pre-commit.ci] pre-commit autoupdate (#11437)                          commit automático
p1 5b241f663  2026-09-23  Merge commit from fork                                                  commit automático
OK 91094f315  2026-09-23  Fix block-scoped disable leaking into sibling elif/else blocks (#11429  
OK a5fc34cd0  2026-09-23  Fix a crash in method-hidden for methods named after a builtin (#11423  
p2 e98777a76  2026-09-23  Fix false positive no-self-use when a method contains a nested method   4 bloques de cambio
p1 7ab05843d  2026-09-23  Fix crash on failed attribute inference (#11372)                        no cierra ninguna issue
p2 41ab7db40  2026-09-24  Add built-in JUnit XML reporter (#10985)                                edita 3 ficheros de código
OK 15a20fc18  2026-09-24  Escape characters XML cannot hold in the JUnit reporter                 
p1 fa74d49a7  2026-09-24  Write the JUnit report as ASCII with character references               no cierra ninguna issue
p2 605a36ecc  2026-09-24  Take the `FORCE_COLOR` and `NO_COLOR` environment variables into accou  edita 5 ficheros de código
p1 d920e321c  2026-09-24  Run two functional tests on PyPy again (#11455)                         no cambia código de pylint/
OK 0e3af28cc  2026-09-24  Fix no-value-for-parameter false negative when kwargs is inferable (#1  
p1 6b0ea6683  2026-09-25  New Checker for exhausted iterator in nested loops (#10570)             no cierra ninguna issue
OK 209ec5500  2026-09-25  Fix false positive for missing-kwoa when **kwargs dict keys are infera  
p1 09c07a30b  2026-09-25  Skip regression_5408 on PyPy again (#11464)                             no cambia código de pylint/
p1 e0c78dab8  2026-09-26  Upgrade astroid to 4.3.2 (#11468)                                       no cambia código de pylint/
p1 3160d6384  2026-09-26  Fix looping-through-iterator false positive when the outer loop walks   no cierra ninguna issue
OK 3fe8a8eea  2026-09-26  Collect type annotations per module in import-private-name (#11467)     
p1 71c4a0e70  2026-09-27  Fix a crash with non-numeric slice bounds in for-loop value length che  no cierra ninguna issue
p1 39e618b13  2026-09-27  Bump the github-actions group with 4 updates (#11478)                   commit automático
p1 39e9fd45c  2026-09-27  Perf: PyLinter._discover_files() skip traversal into ignored directori  no cierra ninguna issue
p1 4f263c11c  2026-09-28  Fix access checks through called methods (#11456)                       no cierra ninguna issue
p1 87351be22  2026-09-28  Update OSS-Fuzz docs for Python 3.14 (#11485)                           no cambia código de pylint/
p2 b877d3b4a  2026-09-28  Do not flag ungrouped imports inside OS platform guards (#11217)        edita 2 ficheros de código
p1 a9ebdf619  2026-09-28  Add regression test for unsubscriptable-object FP on __class_getitem__  no cambia código de pylint/
p1 c741677c6  2026-09-29  [pre-commit.ci] pre-commit autoupdate (#11488)                          commit automático
p1 68366cb7a  2026-09-29  Fix false positive for `unnecessary-lambda` when variable is reassigne  no cierra ninguna issue
OK 914495634  2026-09-29  Fix a crash in import-private-name on attribute access rooted at a non  
p1 92bb7babb  2026-09-29  Bump pylint to 4.1.0, update changelog                                  commit automático
p1 729f7e336  2026-09-29  Upgrade the version to 4.2.0-dev0 following 4.1.0 release               no cambia tests/
p1 06ad7b63c  2026-09-29  Only pin the unreleased dill for the tests (#11497)                     no cambia código de pylint/
p1 1cafd4d2c  2026-09-30  Fix crash (F0002) on call whose class lookup raises InferenceError (#1  no cierra ninguna issue
p1 8e75f5791  2026-09-30  Upgrade astroid to 4.3.3 (#11508)                                       no cambia código de pylint/
OK ce931fafc  2026-10-02  Fix TypeError crash on metaclass with lineno-less name binding (#11511  
p1 8aa55e96c  2026-10-02  Fix crash on TypeVar used as context manager in a with statement (#115  no cierra ninguna issue
p2 ed8bb8f29  2026-10-02  Use `is_typing_member` to determine if a `typing.final` decorator is b  edita 3 ficheros de código
p1 2bc862cb2  2026-10-02  Revert confidence non nullable 11530 (#11532)                           commit automático
p1 ff9047e82  2026-10-03  Fix unnecessary-negation false positive for set subclasses (#11513)     no cierra ninguna issue
OK a5b05cf32  2026-10-03  Honour --module-names in pyreverse's MermaidJS output (#11506)          
OK 86e06e524  2026-10-03  Format integer statistics with diff_string in table_lines_from_stats (  
p1 f3d4de48d  2026-10-03  Add regression tests for #9203 and #9306 (#11547)                       no cambia código de pylint/
p1 24e274194  2026-10-03  Add regression tests for #10609 and #10032 (#11507)                     no cambia código de pylint/
p2 a772825db  2026-10-03  Don't raise super-init-not-called or unused-argument in .pyi stub file  edita 3 ficheros de código
OK eff060e86  2026-10-03  Fix useless-suppression false positive for line-too-long with a # in a  
p1 7c3315cf6  2026-10-03  Allow __main__ in module naming presets (#11538)                        no cierra ninguna issue
p1 c5adf7549  2026-10-03  Document TOML escaping for regular expressions (#11553)                 no cambia código de pylint/
OK ed1c7cb88  2026-10-03  Fix false positive attribute-defined-outside-init for classic property  
p1 44b6e57e8  2026-10-04  Avoid redefined-builtin for inherited parameter names (#11505)          no cierra ninguna issue
OK 8a4be1b80  2026-10-04  Fix unnecessary-ellipsis false positive for Protocol methods in condit  
p1 0a5468f52  2026-10-04  Add a regression test for #10422 (#11558)                               no cambia código de pylint/
p1 7db03e0ff  2026-10-04  Add a regression test for #10972                                        no cambia código de pylint/
p1 3eea3935f  2026-10-04  Add a regression test for #10991                                        no cambia código de pylint/
p1 efea42d19  2026-10-04  Add duplicate-PR and coverage rules to AGENTS.md                        no cambia código de pylint/
p1 24f2c746e  2026-10-04  Move coverage configuration to pyproject.toml                           no cambia código de pylint/
p1 5ee693280  2026-10-04  Measure branch coverage                                                 no cambia código de pylint/
p1 9d452288f  2026-10-04  Fix naming for all-caps callable aliases (#11172)                       no cierra ninguna issue
p1 34594e02e  2026-10-04  Fix false positive ``useless-parent-delegation`` for modified keyword-  no cierra ninguna issue
p1 cc950af94  2026-10-04  Pass the main commit to the pyreverse primer as a bare string (#11564)  no cambia código de pylint/
p1 4aabf7bff  2026-10-04  Bump the github-actions group with 3 updates (#11568)                   commit automático
OK cb8d2b59d  2026-10-04  Fix arguments-differ false positive for overload stubs in subclasses (  
p2 05ccf090d  2026-10-06  Fix ``unused-import`` for names used in a metaclass (#11569)            5 bloques de cambio
p1 13972382d  2026-10-06  Fix bare annotations hiding unbound names in exception paths (#11527)   no cierra ninguna issue
p1 f68b512a4  2026-10-06  [pre-commit.ci] pre-commit autoupdate (#11583)                          commit automático
p1 d090664a7  2026-10-07  Look up the 'main' primer run by commit in the PR primer (#11588)       no cambia código de pylint/
p1 fb38567ef  2026-10-07  Lint 'main' in the PR primer when its 'main' run is not usable (#11589  no cambia código de pylint/
OK 0627ac599  2026-10-07  Fix ``no-member`` false positive in a comprehension behind a false gua  
OK 1a7845c3d  2026-10-07  Fix `used-before-assignment` false positive for tuple targets in multi  
OK ea1e1b518  2026-10-07  Fix used-before-assignment false positive for walrus in comprehension   
p1 39c08fbfa  2026-10-07  Fix nested-min-max suggesting a non-equivalent splat for multi-sequenc  no cierra ninguna issue
OK 276d0a622  2026-10-08  Fix false positive ``not-callable`` / ``not-an-iterable`` for code usi  
p1 7c9992f7d  2026-10-08  Document the ``no-header`` output format (#11599)                       no cambia tests/
OK 1d73ad3c5  2026-10-08  Fix used-before-assignment false positive for lambda parameters (#9126  
p1 d2ee61e16  2026-10-08  Clarify built-in design and optional McCabe checkers (#11605)           no cambia tests/
p1 1e5861d71  2026-10-08  Fix unexpected-keyword-arg false positive for pass-through decorators   no cierra ninguna issue
p1 306952a92  2026-10-08  Fix unreachable false positive for raising generators (#11604)          no cierra ninguna issue
p1 86808dc60  2026-10-08  Fix pyreverse crash on classes with EmptyNode instance attrs (#11278)   no cierra ninguna issue
p1 78530ed76  2026-10-10  Fix IndexError when Enum __init__ has no arguments (#11608) (#11610)    no cierra ninguna issue
p1 cbe0779a2  2026-10-10  Error when several output formats write to stdout (#11602)              no cierra ninguna issue
OK 8d86e624e  2026-10-10  Fix `used-before-assignment` false positive for names bound by an earl  
OK 24eb2a9cb  2026-10-10  Fix duplicate-code crash when min-similarity-lines is 0 (#11626)        
p2 cb2f0ced4  2026-10-10  [pyreverse] Fix hang/RecursionError with --all-associated on classes r  4 bloques de cambio
p1 5fd80be56  2026-10-10  Add visual indicator when score is below fail-under threshold  (#11087  no cierra ninguna issue
p1 59ebe7fed  2026-10-10  Ignore discard variable type redefinitions (#11546)                     no cierra ninguna issue
p1 b42d3deba  2026-10-10  Add regression tests for three false positives that no longer occur (#  no cambia código de pylint/
OK 4898321f0  2026-10-10  Fix protected-access false positive through a subscripted generic base  
p1 637d733e8  2026-10-10  Add message documentation shorthand redirects (#11580)                  no cambia código de pylint/
OK f96d5a830  2026-10-11  Fix arguments-differ false positive for positional-only parameters (#1  
p1 c4b7f2443  2026-10-12  Drop support for Python 3.10                                            no cambia código de pylint/
p1 5214c41fc  2026-10-12  Use enum.StrEnum for the documentation example types                    no cambia código de pylint/
p1 dfe4dcaab  2026-10-12  Remove the functional tests that only ran on Python 3.10                no cambia código de pylint/
p1 a9cbc40de  2026-10-12  Import tomllib directly now that Python 3.11 is the minimum             no cierra ninguna issue
p1 bb46b459f  2026-10-12  Remove the PY311_PLUS constant                                          no cierra ninguna issue
p1 e9f39004d  2026-10-12  Remove min_pyver=3.11 from the functional tests                         no cambia código de pylint/
p1 9f4566698  2026-10-13  [pre-commit.ci] pre-commit autoupdate (#11653)                          commit automático
p1 1a60ec190  2026-10-13  Fix AssertionError when enum_def is None in types checker (#11638) (#1  no cierra ninguna issue
p1 e55ca1097  2026-10-15  Ask once whether a node refers to a member of a module                  no cierra ninguna issue
p1 605a5ebef  2026-10-15  Stop raising an exception at the end of every frame walk                no cambia tests/
p1 8c7809729  2026-10-15  Skip resolving the msgid again when filtering a message in add_message  no cambia tests/
p1 2fc059187  2026-10-16  Recognize a module bound by a dotted import in ``is_module_member`` (#  no cierra ninguna issue
p1 eb290e7b6  2026-10-18  Bump the github-actions group with 5 updates (#11686)                   commit automático
p1 7de4905b1  2026-10-18  Bump the pip group with 2 updates (#11685)                              commit automático
p1 b9d542f25  2026-10-18  Move ``REVERSED_COMPS`` to ``pylint.checkers.utils``                    no cambia tests/
p1 a31f18e22  2026-10-18  Recognize version guards however sys.version_info is spelled            no cierra ninguna issue
p1 f23636e91  2026-10-18  Add invalid-lazy-import for PEP 810 imports Python rejects              no cierra ninguna issue
p1 3f41954ee  2026-10-18  Report a lazy import when py-version is older than 3.15                 no cierra ninguna issue
p1 72449ccb3  2026-10-19  Fix the errors reported by pyright (#11684)                             no cambia tests/
p1 5e998f687  2026-10-20  [pre-commit.ci] pre-commit autoupdate (#11696)                          commit automático
p1 34bc7a2ee  2026-10-22  Write the GitHub release notes during the version bump                  no cambia código de pylint/
p1 797840e1c  2026-10-22  Add the new whatsnew page to the toctree of its major version           no cambia código de pylint/
p1 e2e14369c  2026-10-22  Link every issue a changelog entry refers to                            no cambia código de pylint/
p1 c129ec3bc  2026-10-22  Turn the rst of the GitHub release notes into markdown                  no cambia código de pylint/
p1 ea029ef32  2026-10-22  Only update the primer commit pins for a minor release                  no cambia código de pylint/
p1 12aea4ff1  2026-10-22  Keep an empty expected output specific to recent interpreters           no cierra ninguna issue
p1 ea431fcc1  2026-10-22  Let tbump update the functional tests output without failing            no cambia código de pylint/
p1 e4a4d64a5  2026-10-22  Generate the same configuration examples on every machine               no cambia código de pylint/
p1 d6c8de494  2026-10-22  Keep pylint editable when installing the test requirements              no cambia código de pylint/
p1 81f119013  2026-10-22  Refuse a direct dependency in the package metadata                      no cambia código de pylint/
p1 e15a82ac3  2026-10-22  Remove already released fragments when merging back a maintenance bran  no cambia código de pylint/
p1 72a40fb94  2026-10-22  Fix false positive dict-init-mutate for dictionary references           no cierra ninguna issue
p1 efa1954f6  2026-10-22  Fix used-before-assignment false positive for names shadowed by a late  no cierra ninguna issue
p1 75bb6994c  2026-10-22  Include plugins from the command line in the generated config (#11700)  no cierra ninguna issue
p1 eb81d52ef  2026-10-22  docs: clarify logging format style option (#11710)                      no cambia tests/
p1 fbafbbeeb  2026-10-22  Update `invalid-envvar-default` to `flag os.environ.get` (#10507)       no cierra ninguna issue
p1 7030f3e3e  2026-10-22  Corrected ungrouped-imports example by removing superfluous import (#1  no cambia código de pylint/
p1 c5297c980  2026-10-22  Escape backslashes in the generated reST documentation (#11557)         no cierra ninguna issue
p2 35a9de59e  2026-10-22  Fix duplicate messages from --load-plugins checkers with --jobs > 1 (#  edita 2 ficheros de código
p1 4bcc99137  2026-10-22  Fix crash in use-maxsplit-arg on non-name loop assignment targets (#11  no cierra ninguna issue
p1 e43eb8821  2026-10-23  Visit async for and async with in the basic, refactoring and variables  no cierra ninguna issue
p2 67030c131  2026-10-23  Do not report `too-few-public-methods` for `attr.s`, `attr.dataclass`   edita 2 ficheros de código
OK d77d3778d  2026-10-23  Fix using-constant-test false positive for methods with unknown decora  
p1 7f8835485  2026-10-24  Add a regression test for #9556 (#11729)                                no cambia código de pylint/
p2 a0eb08f72  2026-10-25  Report every copy of a duplicated block in ``duplicate-code`` (#11680)  4 bloques de cambio
p1 5ae34658b  2026-10-25  Fix false positive undefined-variable for walrus in comprehension with  no cierra ninguna issue
p1 d99d11db1  2026-10-25  Bump the github-actions group with 4 updates (#11738)                   commit automático
OK 1f0766403  2026-10-25  Fix module expansion crash when a namespace package also exists in sit  
p1 352aa50ca  2026-10-25  Require every message of For, With and FunctionDef visitors to handle   no cambia código de pylint/
p1 d1b3cc02b  2026-10-25  Count async for in too-many-branches                                    no cierra ninguna issue
p1 9bae38c28  2026-10-25  Check async def in the lru_cache and singledispatch decorator checks    no cierra ninguna issue
p1 e006aa92a  2026-10-25  Check async def methods in bad-dunder-name                              no cierra ninguna issue
p1 c3d566dfe  2026-10-25  Check async for in looping-through-iterator                             no cierra ninguna issue
p1 c7dcc95b5  2026-10-25  Check async def in the refactoring checker's end-of-function checks     no cierra ninguna issue
p1 ce2d57864  2026-10-25  Only accept async dunder methods in async def for bad-dunder-name       no cierra ninguna issue
p1 ec78d27eb  2026-10-25  Key the refactoring checker's return statements by function node        no cierra ninguna issue
p1 274964140  2026-10-25  Track consider-using-with candidates per function                       no cierra ninguna issue
p1 b58ab46b8  2026-10-25  Only report async dunder methods whose result Python cannot await       no cierra ninguna issue
p1 2d34d00cd  2026-10-27  [pre-commit.ci] pre-commit autoupdate (#11742)                          commit automático
p2 278fc1bec  2026-10-27  Report invalid Pyreverse class targets without a traceback (#11711)     edita 2 ficheros de código
p1 43fbbc876  2026-11-01  Simplify dict and set removals (#11772)                                 no cambia tests/
p1 6909288b2  2026-11-02  Bump the github-actions group with 5 updates (#11774)                   commit automático
p1 79c8d0c98  2026-11-03  [pre-commit.ci] pre-commit autoupdate (#11777)                          commit automático
p1 28588e26a  2026-11-09  Do not print an empty spelling suggestion (#11798)                      no cierra ninguna issue
p1 973685271  2026-11-09  [pre-commit.ci] pre-commit autoupdate (#11799)                          commit automático
p1 6187a9918  2026-11-10  Recommend `is` in the comparison-with-callable documentation (#11754)   no cambia código de pylint/
p1 b0d701448  2026-11-13  Correct configuration file discovery documentation (#11795)             no cambia código de pylint/
p1 3724e405a  2026-11-14  Fix method-hidden for inferred properties (#11732)                      no cierra ninguna issue
p1 2ca9b8c6f  2026-11-14  Guarantee deterministic recursive file discovery (#11230)               no cierra ninguna issue
OK 4f515398c  2026-11-14  Fix bad-dunder-name false positives for __prepare__, __mro_entries__,   
OK 29fec2dd0  2026-11-14  Fix crash in logging checker on a non-UTF-8 bytes format string (#1111  
p1 45fb59aee  2026-11-14  Add missing Python 3.14 stdlib deprecations (#11812)                    no cierra ninguna issue
p1 8402d01e7  2026-11-14  Fix false positive unreachable when terminating call is in compound la  no cierra ninguna issue
p1 1d6a41917  2026-11-14  Fix score type annotations (#11829)                                     no cambia tests/
p1 d8c0b1e86  2026-11-15  Bump the github-actions group with 3 updates (#11830)                   commit automático
p1 094e55b8c  2026-11-15  Only infer special method return values that are checked (#11802)       no cambia tests/
p1 9ace8916c  2026-11-17  [pre-commit.ci] pre-commit autoupdate (#11836)                          commit automático
p1 3883d7869  2026-11-17  docs: remove duplicated words in comments and docs (#11837)             no cambia código de pylint/
p1 231df7f30  2026-11-17  Fix implicit string concatenation detection on later lines (#11808)     no cierra ninguna issue
p1 2b643e198  2026-11-18  Detect list() calls without rendering every call as text                no cierra ninguna issue
p1 6c49178dd  2026-11-18  Skip generated-members matching when none are configured                no cambia tests/
p1 c98853a5e  2026-11-18  Skip the bidirectional unicode search on ASCII lines in UTF-8 files     no cambia tests/
p1 18c1d6acf  2026-11-18  Pre-filter tokens before checking for a trailing comma                  no cierra ninguna issue
p1 f41e19d22  2026-11-18  Use a single flag to decide whether to check trailing commas            no cambia tests/
p1 c12f9fef9  2026-11-18  Keep ``#`` inside strings when duplicate-code ignores comments (#11682  no cierra ninguna issue
p1 0fb77a0d0  2026-11-18  Fix consider-using-augmented-assign false positive on chained assignme  no cierra ninguna issue
OK 2402c6dfc  2026-11-18  Fix deprecated-class losing classes of modules listed for several vers  
OK dc362420b  2026-11-18  Report no-member behind an if whose test can be false or true (#11782)  
OK 0fc9b3251  2026-11-18  Check TypeAlias/TypeVar in class bodies against their own naming style  
OK e158e949d  2026-11-18  Fix unused-import for names used in a union inside a string annotation  
p1 120d9f338  2026-11-18  Replace pytest-benchmark with CodSpeed (#11831)                         no cambia código de pylint/
p1 f503a403a  2026-11-18  Add regression tests for open issues already fixed on main (#11850)     no cambia código de pylint/
p1 bb9046749  2026-11-18  Check that only_required_for_messages names registered messages         no cierra ninguna issue
p1 b51a11e09  2026-11-18  Run the design checker's function visit and leave under the same messa  no cierra ninguna issue
p1 b4f92acae  2026-11-19  Benchmark pylint's startup in CodSpeed simulation mode (#11853)         no cambia código de pylint/
p1 2ea30584c  2026-11-20  Replace the pandas example of unnecessary-lambda with a map example (#  no cambia código de pylint/
p1 c7997b765  2026-11-20  Fix Windows initializer path classification (#11615)                    no cierra ninguna issue
p1 0e638f007  2026-11-20  Improve arguments-differ message when parameter totals match (#11132)   no cierra ninguna issue
p1 0cc44c225  2026-11-20  Fix a crash when the output stream cannot encode a message (#11672)     no cierra ninguna issue

210 commits en la ventana; 35 pasan los pasos 1 y 2

  ~/IdeaProjects/TFG-IntelliJ/harnesslab ❯ harnesslab build-tasks                                                                             took  9s  harnesslab
210 commits del 2026-09-01 al 2026-11-20; 35 pasan los pasos 1 y 2. Validando (paso 3)...
[1/35] OK 5e00da601 1 F2P, 0 P2P | Fix a crash in unnecessary-default-type-args for an empty tu
[2/35] OK 5f86c2dd7 4 F2P, 0 P2P | Clarify the target of no-else elif suggestions (#11362)
[3/35] OK 92bb20df6 1 F2P, 0 P2P | Fix not-callable false positive for types.FunctionType (#113
[4/35] OK 1ba410371 1 F2P, 0 P2P | Fix false positive unnecessary-negation on dict view compari
[5/35] OK 91094f315 1 F2P, 69 P2P | Fix block-scoped disable leaking into sibling elif/else bloc
[6/35] OK a5fc34cd0 1 F2P, 0 P2P | Fix a crash in method-hidden for methods named after a built
[7/35] -- 15a20fc18 sin FAIL_TO_PASS | Escape characters XML cannot hold in the JUnit reporter
[8/35] OK 0e3af28cc 2 F2P, 0 P2P | Fix no-value-for-parameter false negative when kwargs is inf
[9/35] OK 209ec5500 1 F2P, 0 P2P | Fix false positive for missing-kwoa when **kwargs dict keys 
[10/35] OK 3fe8a8eea 1 F2P, 5 P2P | Collect type annotations per module in import-private-name (
[11/35] OK 914495634 1 F2P, 0 P2P | Fix a crash in import-private-name on attribute access roote
[12/35] OK ce931fafc 1 F2P, 0 P2P | Fix TypeError crash on metaclass with lineno-less name bindi
[13/35] OK a5b05cf32 1 F2P, 21 P2P | Honour --module-names in pyreverse's MermaidJS output (#1150
[14/35] OK 86e06e524 2 F2P, 2 P2P | Format integer statistics with diff_string in table_lines_fr
[15/35] OK eff060e86 1 F2P, 0 P2P | Fix useless-suppression false positive for line-too-long wit
[16/35] OK ed1c7cb88 1 F2P, 0 P2P | Fix false positive attribute-defined-outside-init for classi
[17/35] OK 8a4be1b80 1 F2P, 0 P2P | Fix unnecessary-ellipsis false positive for Protocol methods
[18/35] OK cb8d2b59d 1 F2P, 0 P2P | Fix arguments-differ false positive for overload stubs in su
[19/35] OK 0627ac599 1 F2P, 0 P2P | Fix ``no-member`` false positive in a comprehension behind a
[20/35] OK 1a7845c3d 1 F2P, 0 P2P | Fix `used-before-assignment` false positive for tuple target
[21/35] OK ea1e1b518 1 F2P, 0 P2P | Fix used-before-assignment false positive for walrus in comp
[22/35] -- 276d0a622 4 tests fallan con gold | Fix false positive ``not-callable`` / ``not-an-iterable`` fo
[23/35] OK 1d73ad3c5 1 F2P, 0 P2P | Fix used-before-assignment false positive for lambda paramet
[24/35] OK 8d86e624e 2 F2P, 0 P2P | Fix `used-before-assignment` false positive for names bound 
[25/35] OK 24eb2a9cb 1 F2P, 14 P2P | Fix duplicate-code crash when min-similarity-lines is 0 (#11
[26/35] OK 4898321f0 1 F2P, 0 P2P | Fix protected-access false positive through a subscripted ge
[27/35] -- f96d5a830 test_patch no aplica | Fix arguments-differ false positive for positional-only para
[28/35] OK d77d3778d 1 F2P, 0 P2P | Fix using-constant-test false positive for methods with unkn
[29/35] OK 1f0766403 1 F2P, 11 P2P | Fix module expansion crash when a namespace package also exi
[30/35] OK 4f515398c 2 F2P, 0 P2P | Fix bad-dunder-name false positives for __prepare__, __mro_e
[31/35] OK 29fec2dd0 1 F2P, 0 P2P | Fix crash in logging checker on a non-UTF-8 bytes format str
[32/35] -- 2402c6dfc sin FAIL_TO_PASS | Fix deprecated-class losing classes of modules listed for se
[33/35] OK dc362420b 1 F2P, 0 P2P | Report no-member behind an if whose test can be false or tru
[34/35] OK 0fc9b3251 1 F2P, 0 P2P | Check TypeAlias/TypeVar in class bodies against their own na
[35/35] OK e158e949d 1 F2P, 0 P2P | Fix unused-import for names used in a union inside a string 

Commits en la ventana:        210
Paso 1 (candidatos):          47
Paso 2 (tamaño, Lite):        35
Paso 3 (validación):          31

Tareas en /Users/rafaelmarquezgonzalez/IdeaProjects/TFG-IntelliJ/harnesslab/data/tasks.jsonl; registro en /Users/rafaelmarquezgonzalez/IdeaProjects/TFG-IntelliJ/harnesslab/data/embudo.csv


  ~/IdeaProjects/TFG-IntelliJ/harnesslab ❯ harnesslab fetch-issues                                                                        took  3m 23s  harnesslab
31 de 31 enunciados tomados de su issue.
Hoja de revisión: /Users/rafaelmarquezgonzalez/IdeaProjects/TFG-IntelliJ/harnesslab/data/revision.csv (31 filas); hojas de lectura en /Users/rafaelmarquezgonzalez/IdeaProjects/TFG-IntelliJ/harnesslab/data/revision/