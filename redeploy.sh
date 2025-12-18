echo "stopping container 'uvicorn'"
sudo docker stop uvicorn
echo "stopped container 'uvicorn'"

echo "deleting container 'uvicorn'"
sudo docker rm uvicorn
echo "deleted container 'uvicorn'"

echo "deleting image 'freightapp'"
sudo docker rmi freightapp
echo "deleted image 'freightapp'"

echo "Pull rebasing changes from git repository"
git pull --rebase
echo "Pulled rebased changes from git repository"

echo "building new image 'freightapp'"
sudo docker build -t freightapp .
echo "creating new container 'uvicorn'"
sudo docker run --restart unless-stopped -d -p 8000:8000 --network nginx_default --network lan_bridge --name uvicorn freightapp
