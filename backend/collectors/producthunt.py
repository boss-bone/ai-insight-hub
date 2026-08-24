"""Product Hunt 采集器（GraphQL API，需要 token 才可用）。"""
from __future__ import annotations

import os
from typing import List

import httpx

from ..config import config
from .base import BaseCollector, RawItem

GRAPHQL_QUERY = """
query {
  posts(order: NEWEST, first: 20) {
    edges {
      node {
        id
        name
        tagline
        url
        description
        createdAt
        topics { edges { node { name } } }
      }
    }
  }
}
"""


class ProductHuntCollector(BaseCollector):
    source_type = "api"

    def __init__(self, source_cfg):
        super().__init__(source_cfg)
        # token 支持三种来源：config / 环境变量 PRODUCTHUNT_TOKEN
        self.token = (
            self.cfg.get("token")
            or os.getenv("PRODUCTHUNT_TOKEN", "")
        )
        self.cfg["token"] = self.token

    def is_available(self) -> bool:
        return bool(self.token)

    async def fetch(self) -> List[RawItem]:
        timeout = config.collector.get("request_timeout", 15)
        headers = config.collector.get("http_headers", {})
        headers.update({
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        })
        async with httpx.AsyncClient(headers=headers, timeout=timeout) as client:
            resp = await client.post(
                self.cfg["endpoint"],
                json={"query": GRAPHQL_QUERY},
            )
            resp.raise_for_status()
            data = resp.json()

        items: List[RawItem] = []
        edges = data.get("data", {}).get("posts", {}).get("edges", [])
        for edge in edges:
            node = edge.get("node", {})
            title = node.get("name", "")
            url = node.get("url", "")
            if not title or not url:
                continue
            topics = [t["node"]["name"] for t in node.get("topics", {}).get("edges", [])]
            items.append(RawItem(
                source_id=self.source_id,
                source_name=self.source_name,
                title=f"{title}：{node.get('tagline', '')}" if node.get("tagline") else title,
                url=url,
                summary=node.get("description") or node.get("tagline") or "",
                published_at=node.get("createdAt") or "",
                extra={"topics": topics},
            ))
        return items
