"""Sound routing identifiers shared by storage and the player."""
EVENT_SOUNDS={'startup':'power_on','complete':'complete','last_complete':'last_complete',
    'denial':'denied','missed_deadline':'deadline','focus':'focus_start','focus_finished':'focus_finished',
    'leisure':'break_redeemed','leisure_expired':'break_expired','error':'error',
    'squish_proud':'squish','squish_peeved':'squish','squish_outraged':'squish',
    'game_offer':'dial','game_start':'focus_start','game_user_win':'last_complete','game_imp_win':'complete','game_draw':'dial','dial':'dial'}
SOUND_IDS=set(EVENT_SOUNDS.values())|{f'cartoon_{n:02}' for n in range(1,51)}|{'silent'}
