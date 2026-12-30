# Drawing uses the documented 384 x 192 pixel area.
COLORS = ((0, 0, 170), (195, 20, 0), (0, 115, 45), (120, 55, 140))
INK = (25, 25, 25)
GRID = (145, 145, 145)


def scale(value, low, high, start, end):
    if low == high:
        return (start + end) // 2
    ratio = max(0., min(1., (value - low) / (high - low)))
    return int(start + ratio * (end - start) + .5)


def segment(plot, x0, y0, x1, y1, color):
    dx, dy = x1 - x0, y1 - y0
    steps = max(abs(dx), abs(dy))
    for i in range(steps + 1):
        x = x0 + (dx * i // steps if steps else 0)
        y = y0 + (dy * i // steps if steps else 0)
        if 0 <= x <= 383 and 0 <= y <= 191:
            plot.set_pixel(x, y, color)


def draw(title, series, labels, cut=None, connect=True, plot=None, style=None):
    if plot is None:
        import casioplot as plot
    points = [(x, y) for _, group in series for x, y in group if y is not None]
    if not points:
        raise ValueError("No hay puntos disponibles")
    low_x, high_x = min(x for x, _ in points), max(x for x, _ in points)
    low_y, high_y = min(y for _, y in points), max(y for _, y in points)
    zero = bool(style and style[2])
    if zero:
        low_y,high_y = min(0.,low_y),max(0.,high_y)
    plot.clear_screen()
    plot.draw_string(5, 2, title[:34], INK, "small")
    plot.draw_string(212, 2, "EXIT, luego f()", INK, "small")
    segment(plot, 45, 29, 45, 153, INK)
    segment(plot, 45, 153, 367, 153, INK)
    plot.draw_string(1, 27, "%.4g" % high_y, INK, "small")
    plot.draw_string(1, 142, "%.4g" % low_y, INK, "small")
    if zero or low_y < 0 < high_y:
        y = scale(0, low_y, high_y, 151, 30)
        segment(plot, 45, y, 367, y, GRID)
        if zero and low_y < 0 < high_y:
            plot.draw_string(28,y-4,"0",GRID,"small")
    if cut is not None and low_x <= cut <= high_x:
        x = scale(cut, low_x, high_x, 47, 365)
        for y in range(28, 151, 6):
            segment(plot, x, y, x, y+2, GRID)
    plot.draw_string(45, 156, labels[0], INK, "small")
    plot.draw_string(280, 156, labels[1], INK, "small")
    if style:
        plot.draw_string(48,18,style[1],INK,"small")
        plot.draw_string(145,156,style[0],INK,"small")
    for i in range(len(series)):
        name, group = series[i]
        join = connect[i] if type(connect)==tuple else connect
        color = COLORS[i % len(COLORS)]
        marker = style[3][i] if style else None
        plot.draw_string(5+95*i, 175, name[:13], color, "small")
        previous = None
        for x, y in group:
            if y is None:
                previous = None
                continue
            pixel = (scale(x, low_x, high_x, 47, 365), scale(y, low_y, high_y, 151, 30))
            if previous is not None and join:
                segment(plot, previous[0], previous[1], pixel[0], pixel[1], color)
            if marker is None:
                plot.set_pixel(pixel[0], pixel[1], color)
                plot.set_pixel(pixel[0]+1, pixel[1], color)
            elif marker:
                for dy in range(-marker,marker+1):
                    radius = marker-abs(dy)//2
                    for dx in range(-radius,radius+1):
                        plot.set_pixel(pixel[0]+dx,pixel[1]+dy,color)
            previous = pixel
    plot.show_screen()
