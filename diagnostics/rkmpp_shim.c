/* rkmpp_shim.c
   gcc -shared -fPIC -O2 -o /tmp/rkmpp_shim.so rkmpp_shim.c -ldl
*/
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>

typedef struct AVCodec AVCodec;

static const AVCodec *(*real_find_decoder)(int);
static const AVCodec *(*real_find_by_name)(const char *);

static const char *pick(int id)
{
    switch (id) {
    case 226: return "av1_rkmpp";
    case 27:  return "h264_rkmpp";
    case 173: return "hevc_rkmpp";
    case 167: return "vp9_rkmpp";
    default:  return NULL;
    }
}

__attribute__((constructor))
static void init(void)
{
    static const char *sons[] = { "libavcodec.so.61", "libavcodec.so.62", NULL };
    void *h = NULL;
    for (int i = 0; sons[i] && !h; i++)
        h = dlopen(sons[i], RTLD_NOW | RTLD_GLOBAL);
    if (h) {
        real_find_decoder = dlsym(h, "avcodec_find_decoder");
        real_find_by_name = dlsym(h, "avcodec_find_decoder_by_name");
    }
    if (!real_find_decoder) real_find_decoder = dlsym(RTLD_NEXT, "avcodec_find_decoder");
    if (!real_find_by_name) real_find_by_name = dlsym(RTLD_NEXT, "avcodec_find_decoder_by_name");

    fprintf(stderr, "[rkmpp-shim] init find=%p by_name=%p via=%s\n",
            (void *)real_find_decoder, (void *)real_find_by_name, h ? "dlopen" : "RTLD_NEXT");
}

const AVCodec *avcodec_find_decoder(int id)
{
    const char *n = pick(id);
    if (n && real_find_by_name) {
        const AVCodec *c = real_find_by_name(n);
        if (c) {
            static int logged;
            if (!logged) { logged = 1; fprintf(stderr, "[rkmpp-shim] using %s\n", n); }
            return c;
        }
    }
    return real_find_decoder ? real_find_decoder(id) : NULL;
}

