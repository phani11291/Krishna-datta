# IIT_Patna_Batch2_Orbit_KrishnaDatta_RadhaKrishna

Team Members: Nori Venkata Phani Krishna Datta and Renduchintala Venkata Radha Krishna.
Duration: approximately 6 minutes 40 seconds. Silent video with no audio stream. Edited real application captures.

## 00:00:00.000 01-intro
Orbit: AI Operations Assistant Using Agentic AI. Team Members: Nori Venkata Phani Krishna Datta and Renduchintala Venkata Radha Krishna. IIT Patna final evaluation. This silent demonstration uses real application captures with captions. It covers knowledge search, ticket lookup, reviewed ticket creation, duplicate detection and error handling using fictional organisational data.

## 00:00:20.457 02-architecture
Orbit addresses repeated information gathering and duplicate support requests. Streamlit provides the interface. LangGraph manages the workflow and retains details across turns. Ollama runs the Qwen two point five, three billion parameter model locally. Python selects and executes the allowed tools. Knowledge articles live in JSON files. SQLite stores employees and tickets. Chat history and workflow checkpoints live in memory, while confirmed tickets survive a conversation reset. The arrows show the component relationships, rather than every internal graph node.

## 00:00:54.138 03-ollama
When a message needs interpretation, Python calls Ollama's local chat endpoint. The model proposes an intent and category in structured JSON. Pydantic checks that output before the workflow uses it. Python controls required fields, duplicate checks, and confirmation. The model never approves a database write. Explicit ticket identifiers and confirmation replies follow deterministic routes. This version uses model assisted routing rather than native Ollama tool calls.

## 00:01:22.315 04-knowledge
The first tool is knowledge search. We ask: How do I reset my VPN password? Orbit returns instructions from its stored article collection and identifies K B zero zero one as a source. A related article can also appear. The intent engine label shows real Ollama inference using the configured Qwen model. Retrieval uses weighted keyword matching. The final instructions come from the retrieved records, so an evaluator can trace the answer to documented content.

## 00:01:49.549 05-lookup
The second tool looks up a ticket. We ask for the status of T C K one thousand and two. Orbit reads the exact stored row and returns in progress, the VPN connection issue, the category, and the employee. Python recognizes the explicit ticket identifier and routes it directly to the lookup tool.

## 00:02:07.339 06-missing
The third tool creates a support request across multiple turns. We report a flickering monitor without an employee identifier. Orbit asks for the missing field while retaining the issue. We then provide employee one zero two six. The assistant validates this fictional employee and displays a review with the hardware category. At this point, no ticket has been saved. The user can confirm, edit, or cancel.

## 00:02:31.374 07-edit
Next we choose Edit ticket. In the form, we correct the description to: My keyboard disconnects during calls. The employee stays the same. Review changes validates the corrected fields and checks duplicates again. Editing invalidates the earlier review, so the old approval cannot save a changed request. Orbit presents the new details and asks for a fresh confirmation. This separates the model's interpretation from the user's decision to create a record. The new issue remains a hardware request.

## 00:03:00.035 08-confirm
Now we select Confirm ticket. Only this explicit action saves the request. The creation tool starts a database transaction and rechecks employee existence and duplicates before inserting. Orbit returns ticket one thousand and five with status open. The identifier and status come from the stored result. One confirmed request creates one new row.

## 00:03:20.808 09-persistence
We start a new conversation and look up the newly created ticket. Orbit returns the saved keyboard description and open status. This demonstrates separate memory lifetimes. Reset clears conversation history and workflow checkpoints. SQLite retains the ticket. A server restart loses chat checkpoints, while the database keeps its stored rows.

## 00:03:41.773 10-duplicate
Now we test duplicate detection in a fresh conversation. We report that the VPN is not working and provide employee one zero two four. That employee already has the active VPN connectivity request, ticket one thousand and two. Orbit returns the existing request instead of saving another one. Matching considers the employee, active status, and compatible issue details. It also distinguishes some problem types and explicit assets. This remains a heuristic and can still make matching mistakes.

## 00:04:10.395 11-not-found
An unknown ticket tests a different path. We ask for ticket nine thousand nine hundred and ninety nine. Orbit explicitly says it cannot find that ticket and asks us to check the identifier. It does not invent a status or reuse an unrelated record. This is an expected missing record response, rather than a service outage.

## 00:04:29.320 12-invalid
For employee validation, we report another issue and supply employee nine nine nine nine. Orbit rejects the unknown employee while keeping the issue description available for correction. No ticket is created. We can provide a valid employee or cancel the pending request. The employee identifiers in this prototype are fictional validation data and do not authenticate a real person.

## 00:04:50.817 13-failures
Service failures have separate handling. Isolated regression tests exercise an unavailable Ollama endpoint, database failure, and malformed knowledge records. These focused tests passed six cases during preparation. When model inference fails, the interface labels the rules fallback visibly. When a data tool fails, Orbit reports an error rather than inventing success. The live captures shown earlier used a working model. We are showing test evidence for outages, not claiming that a live outage occurred during this recording. An uncertain write outcome requires checking stored tickets before retrying.

## 00:05:24.550 14-tests
The project is published on GitHub. A fresh clone installation passed fifty five automated tests, nine real Ollama routing cases, and the end to end three tool workflow. The running application also passed editing, confirmation, duplicate and persistence checks. Verification used Windows with Python and Ollama already installed. These are regression results for the tested cases. Nine routing examples do not establish general model accuracy.

## 00:05:51.087 15-limits
Orbit is a local evaluation prototype. Knowledge search uses keywords, duplicate matching is heuristic, and chat memory is temporary. Production use would need authenticated access and operational controls. The requested Render deployment is prepared with persistent storage, but public publication still needs account access, paid plan approval, and cloud build verification. A prepared configuration is not a live deployment. Cloud performance will need measurement on the selected service.

## 00:06:19.334 16-close
Team Members: Nori Venkata Phani Krishna Datta and Renduchintala Venkata Radha Krishna. The repository includes source code, setup instructions, architecture diagrams and verification reports. Orbit connects language interpretation to controlled IT tools. Thank you for watching this captioned demonstration.
