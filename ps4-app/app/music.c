#include <stdint.h>
#include <stdlib.h>

#include <orbis/AudioOut.h>
#include <orbis/libkernel.h>

#define STB_VORBIS_NO_PUSHDATA_API
#include "stb_vorbis.c"
#include "music.h"

#define LOOP   2027520 // where to go back at the end: make.py prints it
#define GRAIN  1024
#define VOLUME 0.35f

static volatile bool playing;

static void *play(void *arg)
{
	int channels, rate, at = 0;
	short *samples;
	static int16_t out[GRAIN * 2];
	float volume = 0;

	int length = stb_vorbis_decode_filename("/app0/assets/music.ogg", &channels, &rate, &samples);
	if (length <= LOOP || channels != 2 || rate != 48000)
		return NULL;
	sceAudioOutInit();
	int port = sceAudioOutOpen(ORBIS_USER_SERVICE_USER_ID_SYSTEM, ORBIS_AUDIO_OUT_PORT_TYPE_MAIN, 0, GRAIN, rate, ORBIS_AUDIO_OUT_PARAM_FORMAT_S16_STEREO);
	if (port <= 0)
		return NULL;
	for (;;) {
		for (int i = 0; i < GRAIN; i++) {
			// a quarter of a second from silence to full volume
			volume += playing ? VOLUME / 12000 : -VOLUME / 12000;
			volume = volume < 0 ? 0 : volume > VOLUME ? VOLUME : volume;
			out[i * 2] = samples[at * 2] * volume;
			out[i * 2 + 1] = samples[at * 2 + 1] * volume;
			if (volume > 0 && ++at == length)
				at = LOOP;
		}
		sceAudioOutOutput(port, out); // waits for the previous one
	}
}

void music_set(bool on)
{
	static bool started;
	playing = on;
	if (!on || started)
		return;
	started = true;
	OrbisPthread thread;
	OrbisPthreadAttr attr;
	scePthreadAttrInit(&attr);
	scePthreadAttrSetstacksize(&attr, 1 << 20);
	scePthreadCreate(&thread, &attr, play, NULL, "music");
}
