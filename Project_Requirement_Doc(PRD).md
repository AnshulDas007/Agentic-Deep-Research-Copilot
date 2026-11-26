# Product requirements · Agentic Deep-Research Copilot

## User and goal

A student reading unfamiliar papers wants to find the passage behind a claim and ask a follow-up. An interviewer should be able to open the demo, try an example and verify the answer in the cited PDF. The personal edition lets a student use their own papers on a laptop.

## Release scope and acceptance

| User need | Behavior that demonstrates it |
|---|---|
| Explore a paper immediately | Demo startup prepares the five named papers. Every paper has a positive vector count matching its SQLite record before the API serves traffic. |
| Check a claim | A paper search returns up to five passages with filenames and one-based PDF pages. The answer cites supporting evidence or reports insufficient evidence. |
| Inspect the evidence | Expand an answer to read the excerpts that the tool returned. Selecting a demo passage’s page link opens the same one-based page in the source PDF. Reopening a conversation preserves its evidence. |
| Browse the library | Filter indexed papers by filename, open demo originals, or upload a PDF in personal mode. |
| Ask a follow-up | The next question uses recent messages from the active session. Switching chats changes the history supplied to the model. |
| Find related work | The agent can search Semantic Scholar and report temporary unavailability when the service throttles requests. |
| Use a personal library | Personal mode accepts a text PDF up to 10 MiB and retrieves its pages. The UI reports a duplicate filename or an unreadable PDF. |
| Keep a demo chat private | A second visitor cannot read, use or delete another visitor's chat. The API hides the global list and rejects uploads. |
| Stay within a small demo budget | Cap question size, concurrent chats, daily questions, model output and graph steps. The operator verifies the Google account's free tier and current quotas. |
| Resume after a restart | Verify the expected index before reuse. If a paper or vector count is inconsistent, stop startup and explain how to rebuild in a fresh directory. |

## Evaluation

Use the ten-question smoke sheet for direct facts, concepts, cross-paper comparisons, academic search, a follow-up and an unanswerable question. Run the follow-up in the same chat as question 1. For each standalone retrieval question record the top five passages and whether at least one expected source appeared. For cross-paper questions also check whether both sources appeared.

For live answers, open each cited PDF page and compare the claim to its text. Record whether the answer addresses the question, whether each cited page supports the associated claim, any failed tool calls, and elapsed time. Report counts and denominators separately. Seven retrieval prompts and a few live turns are a smoke test. A broader benchmark needs more varied prompts and a separate evaluation run. [Question sheet](evaluation/questions.csv)

## Operating limits

The release targets one application process and a small public corpus. Local uploads are single-user. Public chat ownership lasts for one Streamlit session, and the hosting filesystem can be replaced. External API throttling, unsupported citations and incomplete evidence are expected failure cases to demonstrate in an interview. Persistent accounts, OCR, multi-instance coordination and hosted user uploads are outside this release.
