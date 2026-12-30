/* What the tests read (tools/play.py): the magic, a count of 32-bit words, which copy is whole, and two copies of game_t.
   Call open_telemetry() once, and publish() at the end of every frame. */
#define WORDS (sizeof(game_t) / 4)                      /* at most 64 */
struct { u8 magic[8]; u32 count, live; game_t copy[2]; } telemetry;

/* Lines gone by since the picture ended, which is when a frame's work begins. LINES_IN_ALL is what there is. */
#if defined(CONSOLE_GB) || defined(CONSOLE_GBC)
#define LINES_IN_ALL 154
static u8 lines(void) { u8 v = LY_REG; return v >= 144 ? v - 144 : v + 10; }
#elif defined(CONSOLE_NES)
#define LINES_IN_ALL 262
static u8 lines(void) { return 0; }                     /* the NES cannot tell. Count late frames instead: they show all the same */
#elif defined(CONSOLE_SMS) || defined(CONSOLE_GG)
#define LINES_IN_ALL 262
static u8 lines(void) { u8 v = VCOUNTER; return v < 192 ? (v < 185 ? v + 70 : 255) : v < 219 ? v - 192 : v - 186; }      /* the counter jumps back once */
#elif defined(CONSOLE_MD)
#define LINES_IN_ALL 262
static u8 lines(void) { u16 v = GET_VCOUNTER; v = v >= 224 && v < 235 ? v - 224 : v >= 235 ? v - 218 : v + 38; return v > 255 ? 255 : v; }
#elif defined(CONSOLE_SNES)
#define LINES_IN_ALL 262
static u8 lines(void) {
    static u16 v;
    v = *(vuint8 *)0x213F; v = *(vuint8 *)0x2137; v = *(vuint8 *)0x213D; v |= (*(vuint8 *)0x213D & 1) << 8;
    v = v >= 225 ? v - 225 : v + 37; return v > 255 ? 255 : v;
}
#endif

static void open_telemetry(void) {
    static const u8 magic[8] = {'D', 'E', 'M', 'A', 'K', 'E', '0', '2'};
    static u8 i;
    telemetry.count = WORDS; telemetry.live = 0;
    for (i = 0; i != 8; i++) telemetry.magic[i] = magic[i];
}
static void publish(void) {
    static u8 n;
    game.load = lines();
    n = telemetry.live ? 0 : 1;                         /* fill the copy nobody reads, then switch */
    memcpy(&telemetry.copy[n], &game, sizeof(game_t));
    telemetry.live = n;
}
