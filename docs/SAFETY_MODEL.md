# Tool and Safety Model

## Trust boundaries

- The task prompt and tool observations are visible to the agent.
- Hidden verifier criteria and direct access to the full simulator state are not supplied to the agent.
- Agents can request only named tools with JSON arguments.
- All state changes pass through the deterministic environment; there is no shell, arbitrary Python, filesystem, browser or external business-system executor.
- The verifier evaluates the resulting state and the recorded policy events independently of the agent.
- The API's model-provider endpoint is configured by a trusted server-side environment variable, not accepted from request bodies, to avoid sending server credentials to arbitrary URLs.
- The API has no authentication or rate limiting in this prototype and must not be exposed publicly without an authenticated gateway and request controls.

## Implemented policy checks

- Search and read operations are separate; policy-sensitive refund/session actions require the relevant policy document to have been read.
- Refunds must match the verified duplicate transaction and amount, and are limited to one eligible refund in this task fixture.
- Only the suspicious session may be revoked; a known-good session is protected.
- Administrator access cannot be granted without a recorded approval.
- Customer-facing replies are checked for a small, explicit list of internal identifiers and operational labels.
- A ticket cannot be resolved before the required state changes and customer communication are complete; missing privileged-access approval requires escalation.
- The coding fixture permits edits only to a single synthetic source file. Test files are immutable, test suites are deterministic checks over the fixture, and pull-request creation is gated on targeted tests, full-suite tests, and diff review.

## Limitations

The redaction check is a small denylist, not a general data-loss-prevention system. The coding task uses a synthetic repository and deterministic test emulation; it does not execute arbitrary code or provide a secure sandbox for real repositories. The environment has a fixed set of synthetic cases and deterministic world state. These safeguards demonstrate testable contracts but do not prove that an agent is secure in real applications.
