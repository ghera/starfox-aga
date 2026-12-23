/* scene.h — objects in camera space, sampled from the game (tools/sfdata/dump_objects). */
#ifndef SCENE_H
#define SCENE_H

typedef struct {
	short tick;                       /* simulation tick the sample belongs to */
	short x, y, z;                    /* position in camera space (VIEWPOS + WMAT) */
	unsigned char rx, ry, rz;         /* object rotation, bytes 0..255 */
	unsigned char model;              /* index in g_models[] */
	unsigned char flags;              /* bit 0: ground object (type & 1): +15000 to the
	                                     sort key, like MALLROTZSORT;
	                                     bit 1: billboard (sflags & $20), always facing;
	                                     bit 2: shadow (asf_shadow): flattened matrix, drawn
	                                     before the objects, checkerboard of colour 9 */
	unsigned char slot;               /* record of the game's pool (1..70): same object in the
	                                     next sample, for interpolation; 0 = unknown */
	unsigned char colframe;           /* the game's alx_colframe: bit 7 = fixed frame (& 127),
	                                     otherwise the frame is the current gameframe */
	unsigned char tsx, tsy;           /* texture scroll (auxiliary record +$1CF4/$1CF5):
	                                     added to the texel coordinates, like pose.texture_scroll */
	unsigned char scol;               /* colour of the whole sprite (+$1CDF, extended[21]) */
} SceneObj;

extern const SceneObj g_scene[];
extern const int g_scene_count;
extern const int g_scene_tick_stride;
/* the game's gameframe (WRAM $15BB, +1 every tick) per sample: animated colours */
extern const unsigned char g_scene_gameframe[];
/* camera matrix per sample (Q15, row-major, the same as for the positions): rotates
   the objects into camera space. g_scene_cam_count = 0: absent (object only). */
extern const short g_scene_cam[][9];
extern const int g_scene_cam_count;
/* camera position per sample ($030C). g_scene_campos_count > 0: SceneObj x, y, z are WORLD
   coordinates and the engine transforms them (render.c, RenderTransformAt; milestone 3 step 3a);
   0: they are already in camera space (older data). */
extern const short g_scene_campos[][3];
extern const int g_scene_campos_count;

/* ground palette (16 colours, row 4 of the game's CGRAM) */
extern const unsigned long g_bgpal24[16];

/* palette row 7 (models) of the Corneria frame */
extern const unsigned long g_pal24_level[16];
extern const unsigned long g_pal24_intro[16];   /* the intro's row 7 (tools/sfdata/level_pal.py) */
extern const unsigned long g_palette24[16];   /* stage palette from the CGRAM */
extern const int g_depth_thr[4];             /* thresholds of the 4 depth bands */
extern const int g_depth_off[4][4];          /* the same for the depth offsets 1..4 (RenderItem.depth) */
/* course 1-2's star field (stars12_data.c, resident): the lit pixels of the
   512x512 field, 5 bytes each (x, y u16 little endian, the SNES palette index) —
   tools/sfdata/stars.py, the ROM's two blobs */
extern unsigned long g_star12_n;
extern unsigned char g_star12_pix[];

/* The tables that change with the course (AMIGA-PLAN.md 1-2, 2026-12-12): the archive, the depth
   thresholds, and with them the model set (models.h). Set by CourseUse() on the course's section
   load, before the flight starts; course 1's at the engine's start */
typedef struct {
	const unsigned char *sfs; unsigned long sfs_size;
	const int *depth_thr;
	int space;                       /* no ground, no sky band: the background is black (1-2..1-5) */
	const unsigned long *pal24;      /* the 3D's 16 colours, CGRAM row 7 (play.c CourseUse) */
} CourseSet;
extern CourseSet g_course;
extern int g_play_course;                    /* the course whose data is loaded, 1 = Corneria */
void CourseUse(int course);

#endif
