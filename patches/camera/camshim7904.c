/* Camera HAL wrapper for One UI on the A40.
 * One UI's camera app configures preview, preview callback, a 512x384 thumbnail and a full-size YUV next to the
 * JPEG: four YUV streams, and the HAL accepts three. Its Samsung mode takes four, but a single capture in that mode
 * freezes the ISP and panics the kernel. So the thumbnail, a size only Samsung mode knows, is hidden from the HAL
 * and its buffers are returned as failed.
 * Video mode has no thumbnail but adds the recorder stream; there the full-size YUV is hidden instead.
 * The HAL sends the Samsung shutter notification only in Samsung mode, and the app would wait for it forever, so that
 * feature is removed from the announced list and the app uses the standard shutter event.
 * dynamicShotCondition is reported as 0: the app's multi-frame merge library hangs on this phone. */
typedef unsigned int u32; typedef unsigned long u64;
void *dlopen(const char *, int); void *dlsym(void *, const char *); int __android_log_print(int, const char *, const char *, ...);
#define LOG(...) __android_log_print(4, "A40CamShim", __VA_ARGS__)
#define REAL "/vendor/lib64/hw/camera.real7904.so"
enum { BLOB = 0x21, IMPL_DEF = 0x22, YUV = 0x23, MAX_YUV = 3, MAX_STREAMS = 16, EINVAL_ = 22 };
/* AOSP layout; the HAL library behind camera.real7904.so has its own and converts */
struct stream { int type; u32 w, h; int format; u32 usage, max_buffers; void *priv; u32 data_space; int rotation; const char *phys; void *reserved[6]; };
struct config { u32 n; struct stream **s; };
struct buffer { struct stream *stream; void *handle; int status, acquire, release; };
struct request { u32 frame; const void *settings; struct buffer *input; u32 n; const struct buffer *out; };
struct result { u32 frame; const void *meta; u32 n; const struct buffer *out; const struct buffer *input; u32 partial, nphys; const void *ids, *phys; };
struct notify_msg { int type; struct { u32 frame; struct stream *stream; int code; } error; u64 pad[4]; };
struct entry { u64 index; u32 tag; unsigned char type; u64 count; int *i32; };
struct cb_ops { void (*result)(const struct cb_ops *, const struct result *); void (*notify)(const struct cb_ops *, const struct notify_msg *); void *request_buffers, *return_buffers; const struct cb_ops *orig; const struct device *dev; };
struct device { char common[120]; const void **ops; void *priv; };
struct methods { int (*open)(const void *, const char *, struct device **); };
_Static_assert(__builtin_offsetof(struct stream, max_buffers) == 20 && __builtin_offsetof(struct stream, data_space) == 32 && sizeof(struct stream) == 96, "stream layout");
_Static_assert(__builtin_offsetof(struct device, priv) == 128, "device layout");
_Static_assert(__builtin_offsetof(struct entry, i32) == 24, "metadata entry layout");
_Static_assert(sizeof(struct buffer) == 32 && __builtin_offsetof(struct request, out) == 32, "request layout");
_Static_assert(__builtin_offsetof(struct result, partial) == 40, "result layout");
_Static_assert(__builtin_offsetof(struct notify_msg, error) == 8 && __builtin_offsetof(struct notify_msg, error.code) == 24, "notify layout");
__attribute__((visibility("default"), aligned(8))) char HMI[344];
static const void *real_module; static struct methods *real_methods; static const void **real_ops; static const void *ops[16];
static int (*find_entry)(const void *, u32, struct entry *);
static struct cb_ops cbs[8]; static u32 ncb;
/* shortcut: 2 hidden streams for each of 8 callback slots, raise it if a session ever hides more */
static struct stream *hidden[8][2];

static int slot_of(const struct device *d) {
    for (int i = 0; i < 8; i++) if (cbs[i].dev == d) return i;
    return -1;
}

static void on_result(const struct cb_ops *o, const struct result *r) {
    static const struct { u32 tag; int value; } set[] = {
        { 0x8000003a, 0 },        /* dynamicShotCondition: one frame */
        { 0x8000003c, 0 }, /* dynamicShotExtraInfo */
    };
    struct entry e;
    if (r->meta && find_entry)
        for (int t = 0; t < 2; t++)
            if (find_entry(r->meta, set[t].tag, &e) == 0 && e.type == 1)
                for (u64 i = 0; i < e.count; i++) e.i32[i] = set[t].value;
    o->orig->result(o->orig, r);
}
static void on_notify(const struct cb_ops *o, const struct notify_msg *m) { o->orig->notify(o->orig, m); }
static int initialize(const struct device *d, const struct cb_ops *cb) {
    /* shortcut: 8 wrappers in rotation, the A40 opens at most 2 cameras at once */
    u32 i = __atomic_fetch_add(&ncb, 1, __ATOMIC_RELAXED) % 8;
    struct cb_ops *w = &cbs[i];
    hidden[i][0] = hidden[i][1] = 0;
    w->result = on_result; w->notify = on_notify; w->request_buffers = 0; w->return_buffers = 0; w->orig = cb; w->dev = d;
    return ((int (*)(const struct device *, const struct cb_ops *))real_ops[0])(d, w);
}
static int configure(const struct device *d, struct config *c) {
    struct stream *jpeg = 0, *keep[MAX_STREAMS]; u32 yuv = 0, n = 0, h = 0;
    int slot = slot_of(d);
    if (c->n > MAX_STREAMS || slot < 0) return -EINVAL_;
    hidden[slot][0] = hidden[slot][1] = 0;
    for (u32 i = 0; i < c->n; i++) {
        struct stream *s = c->s[i];
        if (s->type != 0) continue;
        if (s->format == BLOB) jpeg = s;
        if (s->format == YUV || s->format == IMPL_DEF) yuv++;
    }
    /* pass 0 hides thumbnails, pass 1 the full-size YUV, only as long as there are too many YUV streams */
    for (int pass = 0; jpeg && pass < 2; pass++)
        for (u32 i = 0; i < c->n && h < 2 && yuv - h > MAX_YUV; i++) {
            struct stream *s = c->s[i];
            int thumb = s->w <= 512 && s->h <= 512, full = s->w == jpeg->w && s->h == jpeg->h;
            if (s->type == 0 && s->format == YUV && (pass ? full : thumb)) hidden[slot][h++] = s;
        }
    for (u32 i = 0; i < c->n; i++) {
        struct stream *s = c->s[i];
        if (s == hidden[slot][0] || s == hidden[slot][1]) { s->priv = 0; s->max_buffers = 4; s->usage |= 0x20000; /* camera output */ }
        else keep[n++] = s;
    }
    struct stream **all = c->s; u32 total = c->n;
    c->s = keep; c->n = n;
    int r = ((int (*)(const struct device *, struct config *))real_ops[1])(d, c);
    c->s = all; c->n = total;
    LOG("configure %u streams, %u yuv, hidden=%u -> %d", total, yuv, total - n, r);
    return r;
}
static int process(const struct device *d, struct request *q) {
    int (*real)(const struct device *, struct request *) = (int (*)(const struct device *, struct request *))real_ops[4];
    struct buffer keep[MAX_STREAMS], drop[MAX_STREAMS]; u32 n = 0, k = 0; int slot = slot_of(d);
    if (q->n > MAX_STREAMS || slot < 0) return -EINVAL_;
    for (u32 i = 0; i < q->n; i++) if (q->out[i].stream == hidden[slot][0] || q->out[i].stream == hidden[slot][1]) drop[k++] = q->out[i]; else keep[n++] = q->out[i];
    if (!k) return real(d, q);
    const struct buffer *all = q->out; u32 total = q->n, frame = q->frame;
    q->out = keep; q->n = n;
    int r = n ? real(d, q) : 0; /* nothing left for the HAL: fail just this request */
    q->out = all; q->n = total;
    if (r) return r;
    const struct cb_ops *cb = cbs[slot].orig;
    if (!n) {
        struct notify_msg m = { .type = 1, .error = { frame, 0, 2 } }; /* CAMERA3_MSG_ERROR_REQUEST */
        cb->notify(cb, &m);
    }
    for (u32 i = 0; i < k; i++) {
        struct notify_msg m = { .type = 1, .error = { frame, drop[i].stream, 4 } }; /* CAMERA3_MSG_ERROR_BUFFER */
        if (n) cb->notify(cb, &m);
        drop[i].status = 1; drop[i].release = drop[i].acquire; drop[i].acquire = -1;
    }
    struct result res = { .frame = frame, .n = k, .out = drop };
    cb->result(cb, &res);
    LOG("frame %u: returned %u hidden buffer(s) as failed", frame, k);
    return 0;
}
struct info { int facing, orientation; u32 version; void *meta; };
_Static_assert(__builtin_offsetof(struct info, meta) == 16, "camera_info layout");
static int (*real_info)(int, struct info *);
static int get_info(int id, struct info *out) {
    struct entry e;
    int r = real_info(id, out);
    if (r == 0 && out->meta && find_entry && find_entry(out->meta, 0x80000023, &e) == 0 && e.type == 1) /* availableFeatures */
        for (u64 i = 0; i < e.count; i++) if (e.i32[i] == 1) e.i32[i] = 0; /* 1 = shutter notification, 0 is always listed */
    return r;
}
static int open_dev(const void *m, const char *id, struct device **out) {
    (void)m;
    int r = real_methods->open(real_module, id, out);
    if (r || !*out) return r;
    if ((*out)->ops != ops) {
        real_ops = (*out)->ops;
        for (int i = 0; i < 16; i++) ops[i] = real_ops[i];
        ops[0] = (const void *)initialize; ops[1] = (const void *)configure; ops[4] = (const void *)process;
        (*out)->ops = ops;
    }
    for (int i = 0; i < 8; i++) if (cbs[i].dev == *out) cbs[i].dev = 0; /* address reused after close */
    return 0;
}
static struct methods my_methods = { open_dev };
__attribute__((constructor)) static void init(void) {
    void *h = dlopen(REAL, 2), *m = dlopen("libcamera_metadata.so", 2);
    real_module = h ? dlsym(h, "HMI") : 0;
    if (!real_module) { LOG("cannot load " REAL); return; }
    for (int i = 0; i < 344; i++) HMI[i] = ((const char *)real_module)[i];
    real_methods = *(struct methods **)((const char *)real_module + 32);
    *(struct methods **)(HMI + 32) = &my_methods;
    real_info = *(int (**)(int, struct info *))(HMI + 256); /* camera_module_t.get_camera_info, after the 248-byte hw_module_t */
    *(int (**)(int, struct info *))(HMI + 256) = get_info;
    find_entry = m ? (int (*)(const void *, u32, struct entry *))dlsym(m, "find_camera_metadata_entry") : 0;
    LOG("loaded, find_entry=%d", find_entry != 0);
}
