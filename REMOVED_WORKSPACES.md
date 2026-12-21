# Removed: Knowledge Graph, Research Studio, Opportunity Radar

These three pages and their backend modules were removed completely (menu cards, routes `/knowledge-graph`, `/research`, `/radar`,
API routes under `/knowledge-graph`, `/research`, `/radar`, their tests and deployment notes).

- **No database change is needed.** None of them owned a table (the graph only read other tables, Radar read `resume_workspaces`, Research used the generic `user_data` store).
- **Leftover data is harmless.** Old Research/Radar saves may remain as rows in `user_data` (keys `opai-research-v1`, `opai-radar-saved-v1`). They are included in `GET /me/export` and removed by `DELETE /me`. To delete them now: `delete from public.user_data where key in ('opai-research-v1','opai-radar-saved-v1');`
- **Second Brain** no longer offers a "Personal Knowledge Graph" source; saved selections that still contain it are cleaned automatically on the page.
- **Environment variables** `KNOWLEDGE_GRAPH_ENABLED`, `RESEARCH_STUDIO_ENABLED` and `OPPORTUNITY_RADAR_ENABLED` are no longer read and can be deleted from Render.
- The Pricing page no longer lists "Opportunity Radar" or "Personal Knowledge Graph".
