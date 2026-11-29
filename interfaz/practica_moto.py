import pygame
#es un ejemplo para ver la funcion de pygame, aun no se implementan las funciones creadas
pygame.init()

ventana = pygame.display.set_mode((600, 300))
pygame.display.set_caption("Práctica: cruzar el puente")
reloj = pygame.time.Clock()

x_moto = 100
cruzando = False
inicio_cruce = 0
duracion = 2  # segundos que tarda la moto de un extremo al otro
abierta = True

while abierta:
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            abierta = False
        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_SPACE and not cruzando:
                x_moto = 100
                inicio_cruce = pygame.time.get_ticks()
                cruzando = True
    if cruzando:
        transcurrido = (pygame.time.get_ticks() - inicio_cruce) / 1000
        progreso = min(transcurrido / duracion, 1)

        x_moto = int(100 + 400 * progreso)

        if progreso == 1:
            cruzando = False
            print("La moto terminó de cruzar")            
    ventana.fill("white")

    # Puente: un rectángulo marrón y una línea para el suelo.
    pygame.draw.rect(ventana, "tan", (80, 160, 440, 25))
    pygame.draw.line(ventana, "saddlebrown", (80, 160), (520, 160), 3)

    # Moto: dos ruedas y un cuerpo rojo.
    pygame.draw.circle(ventana, "black", (x_moto - 12, 151), 8)
    pygame.draw.circle(ventana, "black", (x_moto + 12, 151), 8)
    pygame.draw.line(ventana, "firebrick",
                     (x_moto - 12, 140), (x_moto + 12, 140), 6)

    pygame.display.flip()
    reloj.tick(60)

pygame.quit()