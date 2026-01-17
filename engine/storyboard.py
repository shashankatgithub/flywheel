from image_gen import generate_image

STORY = [
    "Wide shot of a quiet city at dawn, cinematic",
    "A man walking alone on an empty street, shallow depth of field",
    "Close-up of the man's eyes, emotional, dramatic lighting",
    "A train approaching a platform at night, motion blur"
]

for i, prompt in enumerate(STORY, start=1):
    generate_image(prompt, frame_id=i, seed=100 + i)