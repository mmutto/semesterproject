import numpy as np

def no_tracking(t, amplitude, frequency, offset):
    pass

def sine_wave(t, amplitude, frequency, offset):
    return amplitude * np.sin(2 * np.pi * frequency * t) + offset

def square_wave(t, amplitude, frequency, offset):
    return amplitude * np.sign(np.sin(2 * np.pi * frequency * t)) + offset

def triangle_wave(t, amplitude, frequency, offset):
    return amplitude * (2 * np.abs(2 * ((t * frequency) % 1) - 1) - 1) + offset

def trapezoidal_wave(t, amplitude, frequency, offset):
    """
    Creates the trapeziodal profile with a fixed duty cycle of 50%.
    """

    wave = np.zeros_like(t)
    duty_cycle=0.5
    period = 1 / frequency
    
    # Times
    rise_time = (1 - duty_cycle) / 2 * period 
    fall_time = (1 - duty_cycle) / 2 * period  
    flat_top_time = duty_cycle / 2 * period             
    flat_bottom_time = duty_cycle / 2 * period 

    # Modulo to map t into a single period
    t_mod = t % period

    # Rising edge
    mask_rise = t_mod < rise_time
    wave[mask_rise] = (amplitude / rise_time) * (t_mod[mask_rise]) + offset

    # Flat top
    mask_top = (t_mod >= rise_time) & (t_mod < rise_time + flat_top_time)
    wave[mask_top] = amplitude + offset

    # Falling edge
    mask_fall = (t_mod >= rise_time + flat_top_time) & (t_mod < rise_time + flat_top_time + fall_time)
    wave[mask_fall] = amplitude - (amplitude / fall_time) * (t_mod[mask_fall] - rise_time - flat_top_time) + offset

    # Flat bottom
    mask_bottom = t_mod >= rise_time + flat_top_time + fall_time
    wave[mask_bottom] = offset
    
    return wave

# Dictionary of profiles
PROFILES = {
    "-": no_tracking,
    "Sine Wave": sine_wave,
    "Square Wave": square_wave,
    "Triangle Wave": triangle_wave,
    "Trapeziodal Wave": trapezoidal_wave
}
