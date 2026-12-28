# Handoff format: relationship to MCP and A2A

**Checked:** 28 December 2026  
**Scope:** architectural fit, not a claim of protocol conformance or certification.

## Short answer

The Panini handoff is an **application-level task envelope**. It records the requester's exact words, objective, authority boundary, roles, exceptions, exact terms, constraints, evidence, uncertainty, result and checks. It is not a transport protocol, agent discovery mechanism, authentication system, tool interface or replacement for MCP or A2A.

Use the existing standards for the jobs they already solve:

- **MCP** connects an AI application/agent to tools, resources and prompts.
- **A2A** lets independently operated agents discover one another, exchange messages and coordinate tasks and artifacts.
- **Panini handoff** carries the task's meaning-preservation and evidence requirements inside an MCP resource/tool payload or an A2A message/structured data part.

This separation follows the A2A project's own explanation that MCP is for agent-to-tool/context integration and A2A is for agent-to-agent collaboration. See the official A2A/MCP comparison in the sources below.

## What each standard contributes

| Concern | MCP | A2A | Panini handoff |
|---|---|---|---|
| Connect to tools and context | Core purpose: tools, resources, prompts | Not its primary role | Can be supplied to a tool or exposed as a resource |
| Discover remote agents | Not the core purpose | Agent Cards and discovery | Does not discover agents |
| Send work between agents | Client/server requests to MCP servers | Messages and task operations | Describes what the work means and what must survive |
| Track long-running work | Moved out of the core in the 2026-07-28 version into an official extension, `io.modelcontextprotocol/tasks` | Task lifecycle, status updates, artifacts, streaming and push notifications | Has its own `status` field for the envelope; do not confuse it with A2A Task state |
| Structured payloads | JSON-RPC messages and schema-validated arguments/results | Message Parts can carry text, files/URLs or structured data | JSON Schema Draft 2020-12 envelope; can travel as data/text |
| Authentication and authorization | MCP authorization and host/client security boundaries | A2A authentication, authorization and in-task authorization | Records who is allowed to instruct and what needs approval; does not authenticate anyone or grant permissions |
| Semantic truth | Does not establish truth of tool output | Does not establish truth of agent output | Records provenance, uncertainty and checks; still cannot prove claims true |

## Integration pattern

### 1. Inside an MCP tool workflow

An MCP server may expose:
- a resource containing the original handoff envelope or task record;
- a prompt that tells the model how to process a handoff;
- a tool such as `handoff_validate` or `handoff_compare` that accepts the JSON envelope and returns structured findings.

Keep the MCP tool's own input/output schema valid under the applicable MCP rules. The handoff schema is an application payload schema nested inside that tool contract. Do not rename MCP methods or primitives to Panini-specific terms. MCP's current specification explicitly uses JSON-RPC messages and defines resources, prompts and tools as server features; it also documents JSON Schema 2020-12 support.

An `authority.instructions_from` value is descriptive task data. MCP host permissions, authenticated identity, server-side authorization and user consent remain the actual security controls. Never treat a string in a handoff as proof that its author is authorized.

### 2. Between agents using A2A

A2A can carry the handoff in:
- a text `Part` containing serialized JSON; or
- a structured `Part.data` value where the selected binding/implementation supports it.

The A2A `Message` initiates or continues communication; an A2A `Task` tracks work; an A2A `Artifact` carries generated output. The handoff can be embedded in the message and/or returned as an artifact. Use A2A's task states for transport/workflow progress and the handoff's `status` for the state asserted by that particular envelope. Map them explicitly in an adapter; do not assume their enums or meanings are identical.

Use the A2A Agent Card and protocol negotiation to discover and select a compatible remote agent/interface. The handoff's `recipient` field is not a substitute for Agent Card discovery, endpoint selection, version negotiation or authentication.

A2A v1.0 supports multiple protocol bindings and a common task/message/artifact model. Its official documentation also describes MCP and A2A as complementary: MCP inside an agent for tools/context, A2A between agents.

### 3. Recommended adapter boundary

```text
User / originating application
        |
        v
Panini handoff envelope (meaning, boundaries, evidence, exact terms)
        |
        +---- MCP adapter ----> local/remote tools, resources, prompts
        |
        +---- A2A adapter ----> remote agent message / task / artifact
        |
        v
Panini validator + comparison + human review
```

The adapters should:
1. preserve the original envelope bytes or a canonicalized copy plus its hash;
2. carry the protocol version and task ID across the boundary;
3. reject or quarantine unknown breaking versions rather than silently reinterpret them;
4. preserve original words, authority, roles, exceptions, keep-exact values, checks and unknowns;
5. record transport identity/authentication separately from the envelope's descriptive authority fields;
6. distinguish an agent's claim of completion from independently verified completion;
7. record any field mapping or conversion and never silently convert dates, units, currencies, names or evidence levels.

## What Job 3 does not claim

- It is not MCP-compatible merely because it is JSON.
- It is not A2A-compatible merely because it describes agent handoff.
- It does not implement MCP or A2A transports, discovery, authentication, authorization, streaming, retries or task lifecycle.
- It does not guarantee that a receiving model will obey the envelope.
- JSON Schema validation checks shape, not factual correctness, authority, semantic equivalence or evidence quality.
- The testkit's three-AI relays are manual experiments, not an automated interoperability test suite.

## Official documents reviewed

The documents and official search results below were checked on **28 December 2026**. Access status is recorded per row.

| Document | Official URL | Document/release date | Access |
|---|---|---|---|
| MCP Specification, Basic Protocol / Overview | https://modelcontextprotocol.io/specification/2026-07-28/basic | Versioned specification path: 2026-07-28 | Opened |
| MCP Architecture overview | https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture | Versioned docs path: 2026-07-28 | Opened |
| A2A Protocol Specification | https://a2a-protocol.org/v1.0.0/specification/ | A2A v1.0.0; latest released version shown by official docs on 28 Dec 2026 | Opened |
| A2A and MCP: Detailed Comparison | https://a2a-protocol.org/latest/topics/a2a-and-mcp/ | Current official documentation checked 2026-12-28 | Opened |
| A2A Protocol Ships v1.0 announcement | https://a2a-protocol.org/latest/blog/2026/03/12/a2a-protocol-ships-v10-production-ready-standard-for-agent-to-agent-communication/ | 12 March 2026 | Opened |
| What's New in A2A Protocol v1.0 | https://a2a-protocol.org/latest/whats-new-in-v1/ | v1.0 change summary; checked 2026-12-28 | Opened |

**Access note:** ChatGPT reported opening all six pages. Claude could not reach the two websites, so it checked the main claims against the same projects' official GitHub files on 28 December 2026: MCP `docs/specification/2026-07-28` (overview and changelog), and A2A `docs/specification.md` and `docs/topics/a2a-and-mcp.md`. The announcement and "What's new" pages were not checked a second time. The A2A changelog also lists a 1.0.1 release dated 26 May 2026.

## References and implementation starting points

- MCP specification: https://modelcontextprotocol.io/specification/2026-07-28/basic
- MCP architecture: https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture
- A2A specification: https://a2a-protocol.org/v1.0.0/specification/
- A2A and MCP comparison: https://a2a-protocol.org/latest/topics/a2a-and-mcp/
- A2A v1.0 changes: https://a2a-protocol.org/latest/whats-new-in-v1/

**Recommendation:** Keep the Panini envelope as a small, versioned application contract. Build MCP and A2A adapters around it only when the project needs real tool integration or remote-agent transport. Do not expand the handoff format into a competing transport standard.
