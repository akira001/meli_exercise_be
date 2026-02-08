#!/bin/bash
cd /opt/meli/meli_exercise_be
git pull
cd /opt/meli
sudo docker compose up -d --build meli_exercise_be