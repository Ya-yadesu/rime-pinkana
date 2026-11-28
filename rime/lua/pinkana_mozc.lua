local routing = require("mozc_v2_translator")
local grammar = require("japanese_candidate_grammar")
local ready_path = rime_api.get_user_data_dir() .. "/mozc_v2_mailbox/bridge.ready"

-- Called only for fully parsed romaji when no exact dictionary word leads.
return function(raw)
  if #raw < 6 or #raw > 96 then return end
  local prefer = routing.should_prefer_japanese(raw)
      or raw:match("dayo$") or raw:match("dane$") or raw:match("mashou$")
      or (#raw >= 8 and not routing.is_complete_pinyin(raw))
  if not prefer then return end

  local ready = io.open(ready_path, "r")
  if not ready then return end
  local heartbeat = tonumber(ready:read("*l")) or 0
  ready:close()
  if math.abs(os.time() - heartbeat) > 3 then return end

  local reading = routing.romaji_to_hiragana(raw:gsub("dewa", "deha"))
  local words = routing.query_kana(reading)
  if words then return grammar.rank(reading, words) end
end
