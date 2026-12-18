// Horns, tusks, sabers, eyes, hooves, skin and leather: vertex-coloured, a bit glossy.
shader_type spatial;

uniform float rough = 0.45;
uniform float spec = 0.5;
instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float flash = 0.0;

void fragment() {
	ALBEDO = COLOR.rgb * mix(vec3(1.0), tint.rgb, 0.35);
	ROUGHNESS = rough;
	SPECULAR = spec;
	EMISSION = vec3(0.9, 0.38, 0.12) * flash * 0.45;
}
