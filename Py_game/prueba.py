import pygame

pygame.init()

screen = pygame.display.set_mode((1200, 1200))

subdito = pygame.image.load("minion.png").convert_alpha()
subdito = pygame.transform.scale(subdito,
                                 (subdito.get_width() // 2,
                                  subdito.get_height() // 2))
running = True
x = 0
clock = pygame.time.Clock()

while running:
    data_time = clock.tick(60) / 1000
    screen.fill((30, 30, 30))
    screen.blit(subdito, (x, 30))

    x += 1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    pygame.display.flip()

pygame.quit()



