// Shell fur. The base pass (shell_t = 0) draws the hide; each extra pass draws one shell pushed
// out along the normal, keeping only the strand texels taller than the shell height.
// Vertex colour alpha sets how long the fur is at each point (0 = bare: hooves, nose, skin).
shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform float shell_t = 0.0;
uniform float fur_len = 0.04;
uniform float density = 2.5;
uniform float droop = 0.3;
uniform float sheen = 0.25;
uniform float base_dark = 0.62;
uniform sampler2D strands : filter_linear_mipmap, repeat_enable;
instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float flash = 0.0;

varying float v_fur;

void vertex() {
	v_fur = COLOR.a;
	if (shell_t > 0.0) {
		float len = fur_len * v_fur * shell_t;
		vec3 g = normalize((inverse(MODEL_MATRIX) * vec4(0.0, -1.0, 0.0, 0.0)).xyz);
		VERTEX += NORMAL * len + g * (droop * len * shell_t);
	}
}

void fragment() {
	vec2 s = texture(strands, UV * density).rg;
	float shade;
	if (shell_t > 0.0) {
		if (v_fur < 0.04 || s.r < shell_t) {
			discard;
		}
		shade = mix(base_dark, 1.0, shell_t);
	} else {
		shade = mix(1.0, base_dark, clamp(v_fur * 1.5, 0.0, 1.0));
	}
	vec3 col = COLOR.rgb * tint.rgb * shade * (0.88 + 0.24 * s.g);
	ALBEDO = col;
	ROUGHNESS = 0.92;
	SPECULAR = 0.2;
	RIM = sheen * v_fur;
	RIM_TINT = 0.7;
	EMISSION = vec3(0.9, 0.38, 0.12) * flash * 0.45;
}
