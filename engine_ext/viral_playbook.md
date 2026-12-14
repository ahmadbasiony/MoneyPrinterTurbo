# Viral playbook for our product Shorts (researched 2026-12-15)

**Honest caveat:** YouTube and TikTok do not publish how their ranking works. The numbers below come from creator and tool-company data, not official studies. Treat them as starting points and test them on our own videos.

## What the feed rewards
1. **The swipe decision.** YouTube Studio shows each Short's "viewed vs. swiped away" rate: how many people stayed instead of swiping. This is our first number to watch.
2. **Watch time.** Average percentage viewed = average watch time ÷ video length. Creators commonly aim for about 65%+ on Shorts under 30 seconds.
3. **Rewatches.** When a video loops back into itself, people watch the start again, which pushes the percentage above 100%.

## Rules we apply
| # | Rule | Why | How in our engine |
|---|---|---|---|
| 1 | **Hook in the first 1–2 seconds**, spoken AND written on screen | Most swipes happen in the first ~3 s. Many people watch with the sound off | `--hook "TEXT"`: big text for the first 2.5 s, and the first script line says the same idea |
| 2 | **Open on a person using the product** | Data points to higher retention when a person is shown in the first 3 s | Put a "person using it" picture first in the scenes file |
| 3 | **Change the picture every ~2 s** | Still shots feel slow and people swipe | `--seconds 2.2`, 7–8 pictures |
| 4 | **Keep it 15–20 s** | 11–20 s Shorts had the highest median views (108k-Short dataset) | About 45–55 words of script |
| 5 | **Loop the ending** | A seamless replay counts as more watch time | `--loop`: the last shot is the first shot again |
| 6 | **Sound like a friend, not an ad** | "Person talking to person" hooks beat ad copy | Write "I/you" sentences; no "introducing", no "Hey guys" |
| 7 | **Pay off the hook fast** | If the payoff takes too long, viewers feel tricked and leave | Show or say the answer by second 4–5 |
| 8 | **No hype claims** | Platforms remove exaggerated claims (instant results, miracle cures) | Use "the brand says…" for claims; no prices |
| 9 | **Captions always on** | Sound-off viewing | Already on (word by word) |
| 10 | **Test 3 hooks** | Same video body, different first line, compare the swipe rates | Render 3 versions, post a few days apart |

## Hook types (pick one per video)
- **Curiosity / surprise:** "You're supposed to SLEEP in this mask?"
- **Problem:** "If your skin looks dull every winter, watch this."
- **Result first:** "This is what a night in a jelly mask does." (only if we can show it honestly)
- **Comparison:** "I'd skip the expensive version and get this."
- **POV:** "POV: you found the mask all of Korea is sleeping in."
- **Objection:** "I thought jelly masks were a gimmick until…" Don't use this one with AI visuals: it implies we used the product.

## Script template (about 17 s)
1. **Hook** (1 line, under 2 s): surprise, problem or result.
2. **What it is** (1 line): the product name, said simply.
3. **How it works / why it's different** (2 lines): concrete and visual.
4. **Proof the honest way** (1 line): "The brand says…", or a clear fact (count, size).
5. **Call to action** (short): "Link below."

## Our limits (keep these)
- AI visuals: tick YouTube's "Altered content: Yes" box. YouTube says the label doesn't cut reach or monetization.
- Never pretend we used the product. Don't write "I tried it" or "my skin after".
- #ad label on screen, and the disclosure line at the top of the description.

## Sources
- vidIQ, "How Does the YouTube Shorts Algorithm Work in 2026?": https://vidiq.com/blog/post/youtube-shorts-algorithm/
- quso.ai, Shorts length data (108,138 Shorts): https://quso.ai/research/youtube-shorts-length
- OverseerOS, Shorts length (16,537 videos): https://www.overseeros.com/blog/best-youtube-shorts-length
- Metricool, person in the first 3 s: https://newsletter.metricool.com/p/8-ideas-for-your-short-videos-and-a-100-meter-world-record
- Hubfluence, TikTok Shop hook types: https://www.hubfluence.io/blog/tiktok-shop-video-hook-examples
- YouTube Help, disclosing AI content: https://support.google.com/youtube/answer/14328491
- YouTube blog, AI labels on Shorts: https://blog.youtube/news-and-events/improving-ai-labels-viewers-creators/
