#include <Servo.h>

// --- Configuración de LEDs ---
const int led1 = 4;  
const int led2 = 5;  
const int led3 = 6;  

// --- Configuración del Servo ---
Servo miServo;
const int pinServo = 9;   // Pin PWM para el SG90

void setup() {
  Serial.begin(9600);  

  pinMode(led1, OUTPUT);
  pinMode(led2, OUTPUT);
  pinMode(led3, OUTPUT);

  miServo.attach(pinServo);  // Vincular el servo al pin
  miServo.write(90);         // Posición inicial (neutral)
}

void loop() {
  if (Serial.available()) {
    int valor = Serial.parseInt();  // Lee número enviado (0,1,2,3)

    // Apagar todos los LEDs antes de encender el correspondiente
    digitalWrite(led1, LOW);
    digitalWrite(led2, LOW);
    digitalWrite(led3, LOW);

    // Mover el servo y encender LED según valor
    if (valor == 1) {
      digitalWrite(led1, HIGH);
      miServo.write(0);      // Servo a 0°
    } 
    else if (valor == 2) {
      digitalWrite(led2, HIGH);
      miServo.write(90);     // Servo a 90°
    } 
    else if (valor == 3) {
      digitalWrite(led3, HIGH);
      miServo.write(180);    // Servo a 180°
    }
    else if (valor == 0) {
      // Ningún LED encendido
      miServo.write(0);     // Posición de reposo
    }
  }
}
