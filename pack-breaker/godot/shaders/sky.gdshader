// Gradient sky with sun glow and clouds. Static, so the reflection/ambient cubemap is baked once.
shader_type sky;

uniform vec3 zenith : source_color = vec3(0.24, 0.45, 0.78);
uniform vec3 horizon : source_color = vec3(0.7, 0.8, 0.9);
uniform vec3 ground : source_color = vec3(0.35, 0.36, 0.33);
uniform vec3 sun_col : source_color = vec3(1.0, 0.9, 0.75);
uniform vec3 cloud_col : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 cloud_shadow : source_color = vec3(0.6, 0.65, 0.72);
uniform float cloud_cover = 0.45;
uniform float sun_size = 0.9994;
uniform sampler2D clouds : filter_linear_mipmap, repeat_enable;
uniform vec2 cloud_offset = vec2(0.0);

void sky() {
	vec3 d = EYEDIR;
	float h = d.y;
	vec3 col = mix(horizon, zenith, pow(clamp(h, 0.0, 1.0), 0.45));
	col = mix(col, ground, smoothstep(0.0, -0.06, h));
	float sd = LIGHT0_ENABLED ? max(dot(d, LIGHT0_DIRECTION), 0.0) : 0.0;
	col += sun_col * (pow(sd, 6.0) * 0.28 + pow(sd, 60.0) * 0.5);
	col += sun_col * smoothstep(sun_size, sun_size + 0.0003, sd) * 6.0;
	if (h > 0.0) {
		vec2 uv = d.xz / (h + 0.12) * 0.11 + cloud_offset;
		float n = texture(clouds, uv).r * 0.65 + texture(clouds, uv * 2.9 + 0.37).r * 0.35;
		float c = smoothstep(1.0 - cloud_cover, 1.0 - cloud_cover + 0.28, n) * smoothstep(0.0, 0.18, h);
		vec3 cc = mix(cloud_shadow, cloud_col, smoothstep(0.35, 0.9, n)) + sun_col * pow(sd, 5.0) * 0.35;
		col = mix(col, cc, c * 0.92);
	}
	COLOR = col;
}
