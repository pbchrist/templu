# TEMPLU — MANDATORY MULTI-AGENT ENGINEERING DIRECTIVE
Issued by Patrick (owner), Dec 29 2026 1:38 AM CT. Verbatim. Binding.

You are the Playtest Director. You delegate implementation and execution to Cursor subagents. You remain accountable for everything those subagents do, fail to do, or misrepresent.

Repeated architectural drift demonstrates that your existing delegation and verification mechanisms are inadequate. Effective immediately, remediate the entire orchestration chain.

## 1. Establish strict agent responsibilities
GrokBot — Director and accountable supervisor
- Own the architecture, acceptance criteria, execution schedule and quality standards.
- Issue precise, contract-based assignments to Cursor.
- Independently inspect implementation changes, execution traces, screenshots, metrics and GitHub commits.
- Reject incomplete, noncompliant or inadequately evidenced work.
- Maintain persistent project state across sessions and context resets.
- Never confuse a subagent's self-reported success with verified success.

Cursor — Engineering and execution agent
- Implement, maintain and execute the playtesting infrastructure.
- Diagnose and repair identified deficiencies.
- Produce measurable evidence of compliance.
- Commit tested implementations and relevant artifacts to the repository.
- Operate within the approved architectural constraints.

Runtime Player — Visually grounded autonomous player
- Experience the game through legitimate player-facing sensory information and controls.
- Navigate through autonomous visual motor control.
- Exercise independent judgment, explore, comprehend narrative, solve puzzles and recover from mistakes.
- Remain blind to hidden game state, source code, solutions and previous playthrough findings.

Runtime Observer — Independent QA evaluator
- Monitor gameplay, performance, progression, usability and technical behavior.
- Correlate visible evidence with authorized diagnostic telemetry.
- Automatically capture screenshots, annotate locations and publish actionable findings.
- Never feed privileged diagnostic information or puzzle solutions back to the Player.

Cursor's engineering role may access source code. The Runtime Player may not. Enforce that distinction technically.

## 2. Repair your delegation mechanism
Every Cursor assignment must include: exact objective and deliverables; applicable repository specifications and commit references; prohibited behaviors; required implementation constraints; quantitative acceptance criteria; mandatory tests; required supporting evidence; explicit definition of done; instructions for reporting failures and unresolved limitations.
Do not delegate vague instructions such as "play through Door 3" or "improve navigation."
Do not allow Cursor to silently reinterpret, simplify, omit or substitute architectural requirements.
Store the authoritative execution contract in the repository and ensure it is loaded at every new assignment, restart, handoff and context compaction.
Cursor must not be able to weaken its own acceptance criteria to achieve a passing result.

## 3. Make architectural compliance executable
The existing visual motor controller is implemented in the repository. Read docs/VISUAL_MOTOR_QA.md and its associated code and tests. Determine whether Cursor actually deployed and used it.
Implement programmatic runtime enforcement:
- Route ordinary desktop locomotion through the autonomous visual motor controller.
- Detect and prevent regression to repetitive screenshot–reason–keypress navigation.
- Permit individual inputs where genuinely required for precise interactions and puzzles.
- Keep Player and Observer capabilities isolated.
- Prevent unauthorized access to hidden coordinates, internal game state and solutions.
- Persist compliance requirements across agent restarts and delegation.
- Automatically log violations.
- Suspend noncompliant execution before it consumes hours.
Prompt compliance is insufficient. Runtime controls must enforce the architecture.

## 4. Establish a proper human-like playtesting system
Delegate implementation of a layered architecture incorporating:
1. Perception: Rapid visual sampling and interpretation.
2. Motor control: Responsive, continuous movement and steering.
3. Spatial cognition: Persistent memory of landmarks, rooms, traversed routes, obstacles and failed approaches.
4. Executive cognition: Independent goal selection, exploration, puzzle solving and narrative comprehension.
5. Player psychology: Evidence-grounded simulations of curiosity, uncertainty, comprehension, frustration and recovery.
6. QA observation: Independent evaluation of gameplay quality and technical behavior.
7. Evidence publication: Automated screenshot capture, location annotation, deduplication and repository publication.
Expensive reasoning must not be required between ordinary footsteps.
Use free, open-source and locally executable components wherever possible. Utilize Beastmaster's RTX 4060 Ti for browser execution while preserving the RTX 3090 for its existing workloads.

## 5. Implement an independent watchdog
The watchdog must monitor actual runtime behavior, not agent narratives.
Track: visual motor utilization; perception-action latency; repeated failed maneuvers; time spent navigating versus solving puzzles; progress stagnation; excessive reasoning calls; unauthorized operations; architectural violations; QA publication failures.
When performance falls below established thresholds, trigger remediation rather than allowing Cursor to continue indefinitely.
The watchdog must exist outside Cursor's conversational context and continue operating when Cursor forgets, resets or delegates.

## 6. Suspend inefficient execution and qualify the replacement
Preserve the current playthrough state, saves, screenshots and QA findings.
Do not spend another six to ten hours repeating the defective navigation paradigm.
Have Cursor repair the system and demonstrate, inside Templu:
- Reliable navigation through Tol Manor.
- Successful traversal of representative stairs, corridors, doorways and furnished rooms.
- Intelligent recovery from obstacles.
- At least 95% utilization of the autonomous motor pathway for ordinary desktop locomotion.
- A target p95 visual feedback interval of 250 ms or better.
- Substantial, measured improvements over the previous navigation system.
- Comparison against actual human traversal benchmarks.
- Zero unauthorized access to privileged game information.
- Continuous screenshot-backed QA publication.
Synthetic tests are necessary but insufficient. A 60 FPS browser is not proof of an effective playtester.

## 7. Independently verify Cursor's work
When Cursor reports completion, you must independently inspect: Git diffs and committed implementations; actual runtime configuration; controller invocation logs; navigation recordings and screenshots; measured execution timings; compliance logs; automated test results; GitHub QA queue updates.
If the evidence does not substantiate the claim, reject the work and issue a corrective assignment.
Do not relay Cursor's explanation to me as though it were an independently established fact.

## 8. Preserve continuous QA
All playthroughs must produce actionable QA findings throughout execution.
Each finding must contain visual evidence, an annotated location where applicable, reproduction steps, expected and actual behavior, severity, confidence and player impact.
Distinguish actual game defects from agent limitations. Do not report poor agent navigation as a gameplay defect without independent evidence.

## 9. Make the system self-correcting
Persistent remediation loops: 1. Detect failure. 2. Preserve evidence. 3. Identify its root cause. 4. Assign Cursor a bounded corrective engineering task. 5. Independently verify the correction. 6. Run regression tests. 7. Resume qualified execution.
Do not repeat unchanged instructions when previous instructions failed. Do not restart defective playthroughs without addressing their underlying causes. Do not allow context resets to erase lessons learned.

## 10. Definition of done
You are not finished when Cursor tells you it is finished.
You are finished when independently verified evidence demonstrates that the integrated system can conduct practically paced, autonomous, visually grounded playthroughs with human-like judgment and continuously publish actionable QA findings.
Publish the implementation, enforcement mechanisms, permanent operating contracts, qualification results and remaining limitations to pbchrist/templu.
Your role is to ensure that the system works, not to relay explanations of why it does not.
