// Ground: two base colours mixed by large noise, fine detail noise, and a rock/snow layer whose
// strength comes from vertex colour red (painted from slope and height).
shader_type spatial;

uniform sampler2D detail : filter_linear_mipmap, repeat_enable;
uniform vec3 col_a : source_color = vec3(0.25, 0.32, 0.13);
uniform vec3 col_b : source_color = vec3(0.33, 0.31, 0.18);
uniform vec3 col_c : source_color = vec3(0.45, 0.45, 0.43);
uniform vec3 col_path : source_color = vec3(0.36, 0.3, 0.2);
uniform vec3 col_snow : source_color = vec3(0.9, 0.92, 0.95);
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float n1 = texture(detail, wpos.xz * 0.013).r;
	float n2 = texture(detail, wpos.xz * 0.11).r;
	float n3 = texture(detail, wpos.xz * 0.6).r;
	vec3 c = mix(col_a, col_b, smoothstep(0.38, 0.62, n1));
	c = mix(c, col_path, COLOR.g * smoothstep(0.3, 0.7, n2));
	c *= 0.82 + 0.22 * n2 + 0.12 * n3;
	c = mix(c, col_c * (0.85 + 0.3 * n3), COLOR.r);
	c = mix(c, col_snow * (0.92 + 0.1 * n3), COLOR.b);
	ALBEDO = c;
	ROUGHNESS = 0.96;
	SPECULAR = 0.15;
}
