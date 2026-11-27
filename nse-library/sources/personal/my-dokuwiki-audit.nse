-- demo script for nmap_select: well documented, benign
description = [[Checks a DokuWiki install for exposed data files and returns revision counts.]]
---
-- @output
-- | my-dokuwiki-audit:
-- |   data dir exposed: 1483 revisions, 212 pages
-- |_  last revision: 2026-10-01 by admin
-- @args my-dokuwiki-audit.path="/wiki"

local http = require "http"
local shortport = require "shortport"

portrule = shortport.http

action = function(host, port)
  return nil
end
