shader_type canvas_item;
render_mode unshaded;
// Поверх экрана: чем страшнее, тем гуще по краям чёрные жилы, чем меньше воздуха, тем ближе тёмная вода. Середина всегда чистая.
uniform sampler2D noise : repeat_enable, filter_linear;
uniform float fear = 0.0;
uniform float choke = 0.0;
uniform float beat = 0.0;
void fragment() {
	vec2 p = (UV - 0.5) * vec2(1.0, 0.92);
	float edge = max(abs(p.x), abs(p.y)) * 1.3 + dot(p, p) * 0.7;
	float n = texture(noise, UV * vec2(1.9, 1.1) + vec2(0.0, TIME * 0.006)).r;
	float m = texture(noise, UV * vec2(4.3, 2.5) - vec2(TIME * 0.004, 0.0)).g;
	float vein = pow(1.0 - abs(n * 2.0 - 1.0), 7.0) + 0.6 * pow(1.0 - abs(m * 2.0 - 1.0), 9.0);
	float f = smoothstep(0.3, 1.0, fear);
	float reach = smoothstep(1.02 - f * 0.34 - beat * f * 0.03, 1.12, edge + (n - 0.5) * 0.16);
	float rot = clamp(reach * (0.35 + vein), 0.0, 1.0) * f;
	float w = texture(noise, UV * vec2(1.1, 0.8) + vec2(TIME * 0.03, TIME * 0.05)).b - 0.5;
	float sea = smoothstep(1.0 - choke * 0.62, 1.25 - choke * 0.3, edge + w * 0.28) * choke;
	vec3 c = mix(vec3(0.03, 0.0, 0.01) + vec3(0.32, 0.0, 0.02) * vein * reach * (0.35 + beat), vec3(0.0, 0.03, 0.08), clamp(sea * 1.5 - rot * 0.5, 0.0, 1.0));
	COLOR = vec4(c, clamp(rot * 0.92 + sea * 0.85, 0.0, 0.93));
}
