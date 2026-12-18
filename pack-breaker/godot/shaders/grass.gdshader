// Grass clumps drawn with a MultiMesh. UV.y runs from root (0) to tip (1); blades bend in the wind.
shader_type spatial;
render_mode cull_disabled;

uniform vec3 base_col : source_color = vec3(0.15, 0.25, 0.08);
uniform vec3 tip_col : source_color = vec3(0.5, 0.6, 0.25);
uniform float wind_strength = 0.25;
uniform vec2 wind_dir = vec2(1.0, 0.3);

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = UV.y;
	float w = sin(TIME * 1.7 + wp.x * 0.31 + wp.z * 0.23) * 0.6 + sin(TIME * 3.3 + wp.x * 0.9 + wp.z * 0.7) * 0.25;
	vec3 bend = (inverse(MODEL_MATRIX) * vec4(wind_dir.x, 0.0, wind_dir.y, 0.0)).xyz;
	VERTEX += bend * (w + 0.4) * wind_strength * h * h;
	NORMAL = normalize(mix(NORMAL, vec3(0.0, 1.0, 0.0), 0.7));
}

void fragment() {
	vec3 c = mix(base_col, tip_col, UV.y) * COLOR.rgb;
	ALBEDO = c;
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
	BACKLIGHT = c * 0.5;
}
