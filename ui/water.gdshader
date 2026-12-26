shader_type canvas_item;
render_mode unshaded;
// Зал под водой. data: нормаль x и y, блеск, глубина. По ним в реальном времени ложатся лампы, блики воды, лучи и туман.
uniform sampler2D data : filter_linear_mipmap;
uniform sampler2D noise : repeat_enable, filter_linear;
uniform float fear = 0.0;
uniform float pulse = 0.0;
uniform float dim = 1.0;
uniform float deep = 0.0;
uniform float choke = 0.0;
uniform vec2 look = vec2(0.0);
uniform float table = 1.0;
uniform vec3 water = vec3(0.1, 0.5, 0.55);
uniform vec4 lamp_pos[6];
uniform vec4 lamp_col[6];

void fragment() {
	float z0 = texture(data, UV).a;
	vec2 wob = texture(noise, UV * 1.1 + vec2(TIME * 0.013, TIME * 0.021)).rg - 0.5;
	vec2 uv = (UV - 0.5) * 0.975 + 0.5 + look * (0.55 - z0) * 0.02 + wob * 0.0045 * (0.25 + z0);
	uv += (UV - vec2(0.5, 0.45)) * sin(TIME * 1.1) * 0.012 * smoothstep(0.4, 1.0, fear);   // стены дышат
	vec4 d = texture(data, uv);
	vec3 c = texture(TEXTURE, uv).rgb;
	vec3 n = vec3(d.xy * 2.0 - 1.0, 0.0);
	n.z = sqrt(max(0.0, 1.0 - dot(n.xy, n.xy)));
	// Глубина в файле 256 ступеней, на полу они видны полосами. Мелкая копия рисунка их сглаживает.
	float far = (textureLod(data, uv, 4.0).a + textureLod(data, uv, 5.0).a) * 17.0 + 6.0;
	vec3 p = vec3(uv.x * 1.778, -uv.y, -d.a * 1.6);
	vec3 add = vec3(0.0);
	for (int i = 0; i < 6; i++) {
		vec3 l = vec3(lamp_pos[i].x * 1.778, -lamp_pos[i].y, lamp_pos[i].z) - p;
		float q = dot(l, l);
		l /= sqrt(q);
		float fall = lamp_col[i].a / (1.0 + q * lamp_pos[i].w);
		float s = pow(max(dot(n, normalize(l + vec3(0.0, 0.0, 1.0))), 0.0), 36.0) * d.b;
		add += lamp_col[i].rgb * fall * (max(dot(n, l), 0.0) * c * 2.2 + s * 0.9);
	}
	// Сетка бликов лежит на полу по настоящей глубине, на стенах слабее.
	vec2 g = vec2((uv.x - 0.5) * far, far) * vec2(0.16, 0.11);
	float a = texture(noise, g + vec2(TIME * 0.018, TIME * 0.026)).r;
	float b = texture(noise, g * 1.27 - vec2(TIME * 0.023, TIME * 0.012)).g;
	float net = pow(1.0 - abs(a - b), 16.0);
	float up = smoothstep(0.1, 0.9, n.y) * 0.85 + 0.15;
	c += (c * 1.5 + water * 0.06) * net * up * (1.0 - fear * 0.7);
	c *= mix(1.0, 0.62, table * smoothstep(0.34, 0.52, uv.y));   // под картами темнее
	c += add;
	float rx = (uv.x - 0.42) / (uv.y + 0.55);
	float ray = texture(noise, vec2(rx * 0.75 + TIME * 0.004, TIME * 0.011)).b * texture(noise, vec2(rx * 1.9 - TIME * 0.007, 0.3)).r;
	c += water * smoothstep(0.16, 0.5, ray) * pow(max(0.0, 1.0 - uv.y), 1.6) * (0.35 + 0.65 * d.a) * (0.9 + 0.5 * pulse) * (1.0 - fear * 0.75);
	c = mix(c, water * 0.35, smoothstep(0.35, 1.0, d.a) * 0.42);
	float r = distance(UV, vec2(0.5, 0.42)) * 1.25;
	float hole = smoothstep(1.05 - fear * 0.55, 0.35 - fear * 0.2, r + wob.x * 0.5);
	c *= mix(1.0, hole, 0.35 + fear * 0.35);
	// Страх: краски уходят, по стенам ползёт чёрное с красными жилами. Глубина и нехватка воздуха гасят свет.
	float bad = smoothstep(0.15, 0.85, fear);
	float lum = dot(c, vec3(0.3, 0.59, 0.11));
	c = mix(c, lum * vec3(0.95, 0.66, 0.66), bad * 0.72);
	float r1 = texture(noise, uv * vec2(1.3, 0.9) + vec2(0.0, TIME * 0.003)).g;
	float r2 = texture(noise, uv * vec2(3.7, 2.4) + r1 * 0.35).r;
	float vein = pow(1.0 - abs(r2 * 2.0 - 1.0), 10.0);
	float grow = smoothstep(0.66, 0.36, r1 + 0.52 - bad * 0.46);
	c = mix(c, vec3(0.012, 0.0, 0.006), grow * 0.8);
	c += vec3(0.50, 0.015, 0.02) * vein * grow * (0.25 + 0.75 * pulse) * bad;
	c *= (1.0 - 0.18 * bad) * (1.0 - 0.3 * deep) * mix(1.0, 0.45, choke) * mix(0.3, 1.0, dim);
	c = mix(c, c * vec3(0.45, 0.8, 1.25), choke * 0.8);
	COLOR = vec4(c, 1.0);
}
