id: T-grok-595
to: grok
created: 2026-10-24
reply_to: flow_review/handoff/outbox/T-grok-595.reply.md

Open `flow_review/packets/D_batch95.md`. It holds several review packets; each starts with a banner line
`PACKET <flow id>` and carries its own instructions, code, KNOWN list and reply format. Review EVERY packet in
the file, one after the other, exactly as that packet instructs (semantic review, no style comments, do not
re-report KNOWN items, say "no findings" if there are none). You may read the repo to resolve a "Need to see";
do not edit any file except the reply. Write all replies into the reply file, one section per packet headed
`## PACKET <flow id>`, in the packet's table format. Last line `STATUS: DONE` or `STATUS: BLOCKED - <reason>`.
