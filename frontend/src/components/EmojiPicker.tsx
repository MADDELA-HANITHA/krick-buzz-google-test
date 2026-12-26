import { useState } from 'react'

const EMOJI_CATEGORIES: Record<string, string[]> = {
  'Smileys': [
    '😀','😃','😄','😁','😆','😅','🤣','😂','🙂','🙃','😉','😊','😇','🥰','😍','🤩','😘','😗',
    '😚','😙','😋','😛','😜','🤪','😝','🤑','🤗','🤭','🤫','🤔','🤐','🤨','😐','😑','😶','😏',
    '😒','🙄','😬','😮‍💨','🤥','😌','😔','😪','🤤','😴','😷','🤒','🤕','🤢','🤮','🤧','🥵','🥶',
    '🥴','😵','🤯','🤠','🥳','😎','🤓','🧐','😕','😟','🙁','😮','😯','😲','😳','🥺','😦','😧',
    '😨','😰','😥','😢','😭','😱','😖','😣','😞','😓','😩','😫','🥱','😤','😡','😠','🤬','😈',
  ],
  'Cricket': [
    '🏏','🏆','🥇','🥈','🥉','🏅','🎖️','🎯','🔥','⚡','💥','🚀','🌟','⭐','💫','✨','🎉','🎊',
    '🎈','📣','📢','🎺','🥁','🏟️','🎽','🧢','👟','⏱️','⌛','📊','📈','💯','✅','❌','⚠️','🔔',
  ],
  'Hands': [
    '👍','👎','👏','🙌','👐','🤲','🤝','🙏','✌️','🤞','🤟','🤘','🤙','👈','👉','👆','👇','☝️',
    '✋','🤚','🖐️','🖖','👋','🤏','👌','🤌','💪','🦾','👊','✊','🤛','🤜','🫶','❤️‍🔥','🫡','🤩',
  ],
  'Hearts': [
    '❤️','🧡','💛','💚','💙','💜','🖤','🤍','🤎','💔','❣️','💕','💞','💓','💗','💖','💘','💝',
    '💟','☮️','✝️','☪️','🕉️','☸️','✡️','🔯','♾️','🎵','🎶','👑','💎','🌹','🌸','🌺','🌻','🌈',
  ],
  'Flags': [
    '🇮🇳','🇦🇺','🏴','🇿🇦','🇳🇿','🇵🇰','🇱🇰','🇧🇩','🇦🇫','🇼🇸','🇮🇪','🇿🇼','🇳🇵','🇳🇱','🇺🇸','🇨🇦','🇯🇵','🇧🇷',
    '🇫🇷','🇩🇪','🇪🇸','🇮🇹','🇵🇹','🇦🇷','🇺🇾','🇲🇽','🇰🇷','🇸🇬','🇦🇪','🇸🇦','🇴🇲','🇶🇦','🇰🇪','🇳🇬',
  ],
}

export function EmojiPicker({ onSelect }: { onSelect: (emoji: string) => void }) {
  const [open, setOpen] = useState(false)
  const [tab, setTab] = useState<string>('Smileys')

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        title="Open Emoji Picker"
        className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-white/10 bg-navy-950 text-base transition hover:border-pitch-500/50"
      >
        😀
      </button>

      {open && (
        <div className="absolute bottom-11 left-0 z-50 w-72 rounded-2xl border border-white/15 bg-navy-900 p-2.5 shadow-2xl">
          <div className="mb-2 flex gap-1 overflow-x-auto border-b border-white/10 pb-1.5">
            {Object.keys(EMOJI_CATEGORIES).map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setTab(cat)}
                className={`shrink-0 rounded-lg px-2 py-1 text-[10px] font-bold transition ${
                  tab === cat ? 'bg-pitch-500 text-navy-950' : 'text-slate-300 hover:bg-white/5'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
          <div className="grid max-h-48 grid-cols-7 gap-1 overflow-y-auto pr-0.5">
            {EMOJI_CATEGORIES[tab].map((emoji, idx) => (
              <button
                key={`${emoji}-${idx}`}
                type="button"
                onClick={() => onSelect(emoji)}
                className="flex h-8 w-8 items-center justify-center rounded-lg text-lg transition hover:bg-white/10"
              >
                {emoji}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
